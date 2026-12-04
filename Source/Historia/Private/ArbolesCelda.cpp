#include "ArbolesCelda.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "UObject/Package.h"

AArbolesCelda::AArbolesCelda()
{
	PrimaryActorTick.bCanEverTick = false;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	Raiz->SetMobility(EComponentMobility::Static);
	RootComponent = Raiz;
}

void AArbolesCelda::AnadirInstancias(UStaticMesh* Malla, const TArray<FTransform>& Transformaciones, float DistanciaInicioDesvanecer,
	float DistanciaFin, bool bColision)
{
	if (!Malla || Transformaciones.Num() == 0)
	{
		return;
	}
	ApuntarColision();

	// Un grupo por malla: si ya existe se reutiliza
	UHierarchicalInstancedStaticMeshComponent* Grupo = nullptr;
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G && G->GetStaticMesh() == Malla)
		{
			Grupo = G;
			break;
		}
	}
	if (!Grupo)
	{
		Modify();
		Grupo = NewObject<UHierarchicalInstancedStaticMeshComponent>(this, NAME_None, RF_Transactional);
		Grupo->SetStaticMesh(Malla);
		Grupo->SetMobility(EComponentMobility::Static);
		Grupo->SetupAttachment(Raiz);
		Grupo->SetCullDistances((int32)DistanciaInicioDesvanecer, (int32)DistanciaFin);
		// En el editor nunca hay choques (los activa el juego de cerca, segun ColisionDeseada)
		const bool bColisionAhora = bColision && !bPreparadoEditor;
		Grupo->SetCollisionEnabled(bColisionAhora ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		Grupo->SetCollisionProfileName(bColision ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
		if (!bColisionAhora)
		{
			Grupo->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		Grupo->bAffectDistanceFieldLighting = false;
		Grupo->SetCastShadow(true);
		Grupo->WorldPositionOffsetDisableDistance = DistanciaViento;
		Grupo->SetVisibility(true);
		AddInstanceComponent(Grupo);
		Grupo->RegisterComponent();
		Grupos.Add(Grupo);
		ColisionDeseada.Add(bColision);
	}

	// Las transformaciones llegan en coordenadas del mundo
	Grupo->AddInstances(Transformaciones, false, true);

	// Al rellenar el trozo se queda visible; el gestor del editor lo vuelve a decidir
	PonerVisible(true);
	bDibujado = true;
	Caja = FBox(ForceInit);
	CalcularDistanciaDibujo();
}

void AArbolesCelda::Vaciar()
{
	Modify();
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G)
		{
			RemoveInstanceComponent(G);
			G->DestroyComponent();
		}
	}
	Grupos.Empty();
	ColisionDeseada.Empty();
	Caja = FBox(ForceInit);
}

int32 AArbolesCelda::TotalInstancias() const
{
	int32 Total = 0;
	for (const UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		Total += G ? G->GetInstanceCount() : 0;
	}
	return Total;
}

void AArbolesCelda::PostLoad()
{
	Super::PostLoad();
	// Se prepara antes de registrar las piezas: asi no se crean millones de choques ni se suben
	// todos los arboles a la tarjeta grafica al cargar.
	if (!GIsEditor || GetOutermost()->HasAnyPackageFlags(PKG_PlayInEditor))
	{
		PrepararParaJuego();  // juego empaquetado, "-game" o Play en el editor
	}
	else
	{
		PrepararParaEditor();
	}
}

void AArbolesCelda::PostDuplicate(bool bDuplicateForPIE)
{
	Super::PostDuplicate(bDuplicateForPIE);
	// "Play" dentro del editor: el mundo del juego es una copia del del editor
	if (bDuplicateForPIE)
	{
		bPreparadoEditor = false;
		PrepararParaJuego();
	}
}

void AArbolesCelda::ApuntarColision()
{
	// Trozos guardados antes de existir ColisionDeseada: sus piezas aun tienen los choques correctos
	if (ColisionDeseada.Num() == Grupos.Num())
	{
		return;
	}
	ColisionDeseada.Reset();
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		ColisionDeseada.Add(G && G->GetCollisionEnabled() != ECollisionEnabled::NoCollision);
	}
}

void AArbolesCelda::CalcularDistanciaDibujo()
{
	float MaxCull = 0.f;
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G)
		{
			MaxCull = FMath::Max(MaxCull, (float)G->InstanceEndCullDistance);
		}
	}
	DistanciaDibujo = (MaxCull > 0.f ? MaxCull : 90000.f) + MargenDibujo;
}

void AArbolesCelda::CalcularCaja()
{
	Caja = FBox(ForceInit);
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G && G->GetInstanceCount() > 0)
		{
			// Limites de todas las copias (las piezas ocultas no siempre tienen sus limites al dia)
			for (int32 i = 0; i < G->GetInstanceCount(); i += FMath::Max(1, G->GetInstanceCount() / 64))
			{
				FTransform T;
				if (G->GetInstanceTransform(i, T, true))
				{
					Caja += T.GetLocation();
				}
			}
		}
	}
	if (!Caja.IsValid)
	{
		Caja = FBox(GetActorLocation() - FVector(100000.f), GetActorLocation() + FVector(100000.f));
	}
	Caja = Caja.ExpandBy(FVector(3000.f, 3000.f, 100000.f));
}

void AArbolesCelda::PonerVisible(bool bVisible)
{
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G)
		{
			G->SetVisibility(bVisible);
		}
	}
}

void AArbolesCelda::PrepararParaJuego()
{
	if (bPreparado)
	{
		return;
	}
	bPreparado = true;
	ApuntarColision();
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G)
		{
			G->WorldPositionOffsetDisableDistance = DistanciaViento;
			G->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
	PonerVisible(false);
	CalcularDistanciaDibujo();
	bDibujado = false;
	bConColision = false;
}

void AArbolesCelda::PrepararParaEditor()
{
	if (bPreparadoEditor)
	{
		return;
	}
	bPreparadoEditor = true;
	ApuntarColision();
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G)
		{
			G->WorldPositionOffsetDisableDistance = DistanciaViento;
			G->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
	PonerVisible(false);
	CalcularDistanciaDibujo();
	bDibujado = false;
}

void AArbolesCelda::ActualizarEditor(bool bHayPunto, const FVector& Punto)
{
	if (!bPreparadoEditor)
	{
		return;
	}
	bool bDibujar = false;
	if (bHayPunto)
	{
		if (!Caja.IsValid)
		{
			CalcularCaja();
		}
		bDibujar = FVector::Dist2D(Caja.GetClosestPointTo(Punto), Punto) < DistanciaDibujo;
	}
	if (bDibujar != bDibujado)
	{
		bDibujado = bDibujar;
		PonerVisible(bDibujar);
	}
}

void AArbolesCelda::BeginPlay()
{
	Super::BeginPlay();
	PrepararParaJuego();
	CalcularCaja();
	Actualizar();
	// Cada trozo mira cada medio segundo (con un desfase distinto para no ir todos a la vez)
	GetWorldTimerManager().SetTimer(Temporizador, this, &AArbolesCelda::Actualizar, 0.5f, true, FMath::FRandRange(0.f, 0.5f));
}

void AArbolesCelda::EndPlay(const EEndPlayReason::Type Motivo)
{
	GetWorldTimerManager().ClearTimer(Temporizador);
	Super::EndPlay(Motivo);
}

void AArbolesCelda::Actualizar()
{
	FVector Punto;
	if (APlayerCameraManager* Camara = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		Punto = Camara->GetCameraLocation();
	}
	else if (APawn* Jugador = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		Punto = Jugador->GetActorLocation();
	}
	else
	{
		return;
	}
	// Distancia en horizontal del punto al trozo (0 si esta dentro)
	const FVector Cercano = Caja.GetClosestPointTo(Punto);
	const float Dist = FVector::Dist2D(Cercano, Punto);

	const bool bDibujar = Dist < DistanciaDibujo;
	if (bDibujar != bDibujado)
	{
		bDibujado = bDibujar;
		PonerVisible(bDibujar);
	}

	const bool bColision = Dist < DistanciaColision;
	if (bColision != bConColision)
	{
		bConColision = bColision;
		for (int32 i = 0; i < Grupos.Num(); ++i)
		{
			if (Grupos[i] && ColisionDeseada.IsValidIndex(i) && ColisionDeseada[i])
			{
				Grupos[i]->SetCollisionEnabled(bColision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
			}
		}
	}
}
