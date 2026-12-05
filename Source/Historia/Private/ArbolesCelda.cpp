#include "ArbolesCelda.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedSkinnedMeshComponent.h"
#include "Engine/SkinnedAsset.h"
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

namespace
{
	// Etiqueta de los grupos de cilindros invisibles (solo choque) de los arboles con esqueleto
	const FName EtiquetaSoloChoque(TEXT("SoloChoque"));

	// Los arboles con esqueleto no se animan: sin esto cada grupo recalcula sus limites (recorriendo todas
	// sus copias) en cada fotograma, aunque este oculto. Con todo el mapa plantado el juego bajaba a 15 fps.
	void ApagarTick(UInstancedSkinnedMeshComponent* Grupo)
	{
		if (Grupo)
		{
			// Antes de registrarse: no llega a apuntarse al tick. Despues: se apaga.
			if (!Grupo->IsRegistered())
			{
				Grupo->PrimaryComponentTick.bCanEverTick = false;
			}
			// Sus sombras no cambian: la tarjeta grafica las guarda en vez de redibujarlas cada fotograma
			if (!Grupo->IsRegistered())
			{
				Grupo->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Static;
			}
			Grupo->PrimaryComponentTick.bStartWithTickEnabled = false;
			Grupo->SetComponentTickEnabled(false);
			Grupo->bTickInEditor = false;
		}
	}
}

void AArbolesCelda::AnadirInstanciasEsqueleto(USkinnedAsset* Malla, const TArray<FTransform>& Transformaciones,
	float DistanciaInicioDesvanecer, float DistanciaFin, float RadioChoque, float AltoChoque, UStaticMesh* MallaChoque)
{
	if (!Malla || Transformaciones.Num() == 0)
	{
		return;
	}
	ApuntarColision();

	UInstancedSkinnedMeshComponent* Grupo = nullptr;
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		if (G && G->GetSkinnedAsset() == Malla)
		{
			Grupo = G;
			break;
		}
	}
	if (!Grupo)
	{
		Modify();
		Grupo = NewObject<UInstancedSkinnedMeshComponent>(this, NAME_None, RF_Transactional);
		Grupo->SetupAttachment(Raiz);
		Grupo->SetSkinnedAssetAndUpdate(Malla);
		Grupo->SetCullDistances((int32)DistanciaInicioDesvanecer, (int32)DistanciaFin);
		Grupo->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Grupo->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		Grupo->bAffectDistanceFieldLighting = false;
		Grupo->SetCastShadow(true);
		Grupo->SetVisibility(true);
		ApagarTick(Grupo);
		AddInstanceComponent(Grupo);
		Grupo->RegisterComponent();
		GruposEsqueleto.Add(Grupo);
	}
	TArray<int32> Animaciones;
	Animaciones.Init(0, Transformaciones.Num());
	Grupo->AddInstances(Transformaciones, Animaciones, false, true);

	// Choque: una forma invisible por tronco (grupo de instancias normal, con la etiqueta SoloChoque)
	UStaticMesh* Cilindro = nullptr;
	if (!MallaChoque && RadioChoque > 0.f && AltoChoque > 0.f)
	{
		Cilindro = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	}
	if (MallaChoque || Cilindro)
	{
		{
			TArray<FTransform> Troncos;
			Troncos.Reserve(Transformaciones.Num());
			for (const FTransform& T : Transformaciones)
			{
				if (MallaChoque)
				{
					Troncos.Add(T);  // la malla de choque esta hecha en el espacio del arbol
					continue;
				}
				const float S = T.GetScale3D().X;
				// El cilindro del motor mide 100 x 100 x 100 cm con el centro en el medio
				Troncos.Add(FTransform(FRotator(0.f, T.Rotator().Yaw, 0.f), T.GetLocation() + FVector(0.f, 0.f, AltoChoque * S * 0.5f),
					FVector(RadioChoque * S / 50.f, RadioChoque * S / 50.f, AltoChoque * S / 100.f)));
			}
			const int32 Antes = Grupos.Num();
			AnadirInstancias(MallaChoque ? MallaChoque : Cilindro, Troncos, DistanciaInicioDesvanecer, DistanciaFin, true);
			for (int32 i = Antes; i < Grupos.Num(); ++i)
			{
				Grupos[i]->ComponentTags.AddUnique(EtiquetaSoloChoque);
				Grupos[i]->SetVisibility(false);
				Grupos[i]->SetHiddenInGame(true);
				Grupos[i]->SetCastShadow(false);
			}
		}
	}

	PonerVisible(true);
	bDibujado = true;
	Caja = FBox(ForceInit);
	CalcularDistanciaDibujo();
}

void AArbolesCelda::Vaciar()
{
	Modify();
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		if (G)
		{
			RemoveInstanceComponent(G);
			G->DestroyComponent();
		}
	}
	GruposEsqueleto.Empty();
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
		Total += (G && !G->ComponentHasTag(EtiquetaSoloChoque)) ? G->GetInstanceCount() : 0;
	}
	for (const UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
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
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		if (G)
		{
			int32 Inicio = 0, Fin = 0;
			G->GetCullDistances(Inicio, Fin);
			MaxCull = FMath::Max(MaxCull, (float)Fin);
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
	// Los arboles con esqueleto no se recorren: se cuenta el trozo entero (2 x 2 km alrededor de su centro)
	if (!Caja.IsValid || GruposEsqueleto.Num() > 0)
	{
		Caja += FBox(GetActorLocation() - FVector(100000.f), GetActorLocation() + FVector(100000.f));
	}
	Caja = Caja.ExpandBy(FVector(3000.f, 3000.f, 100000.f));
}

void AArbolesCelda::PonerVisible(bool bVisible)
{
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G && !G->ComponentHasTag(EtiquetaSoloChoque))
		{
			G->SetVisibility(bVisible);
		}
	}
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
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
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		ApagarTick(G);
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
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		ApagarTick(G);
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
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		ApagarTick(G);
	}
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
