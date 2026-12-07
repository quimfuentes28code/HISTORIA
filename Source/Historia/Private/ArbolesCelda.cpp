#include "ArbolesCelda.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedSkinnedMeshComponent.h"
#include "Engine/SkinnedAsset.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "LandscapeProxy.h"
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
	// Etiqueta de los grupos de arboles lejanos (version simple)
	const FName EtiquetaLejano(TEXT("Lejano"));

	bool EsLejano(const UPrimitiveComponent* G)
	{
		return G && G->ComponentHasTag(EtiquetaLejano);
	}

	// Los arboles con esqueleto no se animan: sin esto cada grupo recalcula sus limites (recorriendo todas
	// sus copias) en cada fotograma, aunque este oculto. Con todo el mapa plantado el juego bajaba a 15 fps.
	void ApagarTick(UInstancedSkinnedMeshComponent* Grupo)
	{
		if (Grupo)
		{
			// El tick se deja apagado, pero puede encenderse un momento (PonerVisible): al hacerse visible el
			// grupo necesita un fotograma con tick para mandar la postura de sus huesos a la tarjeta grafica.
			// Sin ella, las hojas (ensamblado Nanite pegado a los huesos) caian todas al pie del tronco y se
			// veian como charcos verdes en el suelo.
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
		Total += (G && !G->ComponentHasTag(EtiquetaSoloChoque) && !EsLejano(G)) ? G->GetInstanceCount() : 0;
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

namespace
{
	// Radio (cm, con escala 1) alrededor de la base donde se mira el suelo al plantar
	constexpr double RadioBasePegar = 40.0;

	// Altura del Landscape en (X, Y), ignorando todo lo demas (arboles, rocas, agua). false si no hay suelo.
	bool AlturaSuelo(UWorld* Mundo, double X, double Y, double ZRef, double& OutZ)
	{
		TArray<FHitResult> Golpes;
		FCollisionObjectQueryParams Tipos(ECC_WorldStatic);
		FCollisionQueryParams Param(TEXT("PegarAlSuelo"), true);
		Mundo->LineTraceMultiByObjectType(Golpes, FVector(X, Y, ZRef + 50000.0), FVector(X, Y, ZRef - 50000.0), Tipos, Param);
		for (const FHitResult& G : Golpes)
		{
			if (Cast<ALandscapeProxy>(G.GetActor()))
			{
				OutZ = G.ImpactPoint.Z;
				return true;
			}
		}
		return false;
	}

	// Nueva Z de la base de una copia (Z actual, posicion y escala); devuelve false si no hay que moverla
	bool NuevaAltura(UWorld* Mundo, const FVector& P, double Escala, double Radio, double Hundir, double EnterradoMax, double& OutZ)
	{
		double Centro = 0.0;
		if (!AlturaSuelo(Mundo, P.X, P.Y, P.Z, Centro))
		{
			return false;
		}
		double Minimo = Centro;
		const double R = FMath::Clamp(Radio * Escala, 20.0, 150.0);
		for (int32 k = 0; k < 6; ++k)
		{
			const double A = k * UE_DOUBLE_PI / 3.0;
			double Z = 0.0;
			if (AlturaSuelo(Mundo, P.X + FMath::Cos(A) * R, P.Y + FMath::Sin(A) * R, P.Z, Z))
			{
				Minimo = FMath::Min(Minimo, Z);
			}
		}
		const double Objetivo = Minimo - Hundir * Escala;
		if (P.Z > Objetivo + 2.0)                            // flota (aunque sea un poco)
		{
			OutZ = Objetivo;
			return true;
		}
		if (P.Z < Centro - EnterradoMax * FMath::Max(1.0, Escala))   // demasiado enterrado
		{
			OutZ = Objetivo;
			return true;
		}
		return false;
	}
}

int32 AArbolesCelda::QuitarBajoAltura(FVector2D Min, FVector2D Max, float ZMax)
{
	const FBox2D Zona(Min, Max);
	auto Sobra = [&Zona, ZMax](const FVector& P) { return P.Z < ZMax && Zona.IsInside(FVector2D(P)); };
	int32 Quitados = 0;
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (!G || EsLejano(G))
		{
			continue;  // los lejanos se rehacen con CrearLejanos
		}
		TArray<int32> Lista;
		for (int32 i = 0; i < G->GetInstanceCount(); ++i)
		{
			FTransform T;
			if (G->GetInstanceTransform(i, T, true) && Sobra(T.GetLocation()))
			{
				Lista.Add(i);
			}
		}
		if (Lista.Num() > 0)
		{
			Modify();
			G->Modify();
			G->RemoveInstances(Lista);
			Quitados += Lista.Num();
		}
	}
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		if (!G)
		{
			continue;
		}
		TArray<FPrimitiveInstanceId> Lista;
		for (int32 i = 0; i < G->GetInstanceCount(); ++i)
		{
			const FPrimitiveInstanceId Id = G->GetInstanceId(i);
			FTransform T;
			if (G->GetInstanceTransform(Id, T, true) && Sobra(T.GetLocation()))
			{
				Lista.Add(Id);
			}
		}
		if (Lista.Num() > 0)
		{
			Modify();
			G->Modify();
			G->RemoveInstances(Lista);
			G->MarkRenderStateDirty();
			Quitados += Lista.Num();
		}
	}
	return Quitados;
}

int32 AArbolesCelda::PegarAlSuelo(float Hundir, float EnterradoMax)
{
	UWorld* Mundo = GetWorld();
	if (!Mundo)
	{
		return 0;
	}
	int32 Movidos = 0;
	const FTransform Actor = GetActorTransform();
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (!G || EsLejano(G) || !G->GetStaticMesh() || G->GetInstanceCount() == 0)
		{
			continue;
		}
		const FString Nombre = G->GetStaticMesh()->GetName();
		if (Nombre == TEXT("Cylinder"))
		{
			continue;  // cilindros de choque antiguos (estan desplazados hacia arriba): se dejan
		}
		// Radio de la base igual para todos: asi el tronco invisible de choque se mueve igual que su arbol
		const double Radio = RadioBasePegar;
		TArray<FTransform> Nuevas;
		Nuevas.SetNum(G->GetInstanceCount());
		bool bCambio = false;
		for (int32 i = 0; i < Nuevas.Num(); ++i)
		{
			FTransform T;
			G->GetInstanceTransform(i, T, true);
			double Z = 0.0;
			if (NuevaAltura(Mundo, T.GetLocation(), T.GetScale3D().Z, Radio, Hundir, EnterradoMax, Z))
			{
				T.SetLocation(FVector(T.GetLocation().X, T.GetLocation().Y, Z));
				bCambio = true;
				++Movidos;
			}
			Nuevas[i] = T;
		}
		if (bCambio)
		{
			Modify();
			G->Modify();
			G->BatchUpdateInstancesTransforms(0, Nuevas, true, true, true);
		}
	}
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		if (!G || !G->GetSkinnedAsset())
		{
			continue;
		}
		const double Radio = RadioBasePegar;
		const int32 N = G->GetInstanceCount();
		bool bCambio = false;
		for (int32 i = 0; i < N; ++i)
		{
			const FPrimitiveInstanceId Id = G->GetInstanceId(i);
			FTransform T;
			if (!G->GetInstanceTransform(Id, T, true))
			{
				continue;
			}
			double Z = 0.0;
			if (NuevaAltura(Mundo, T.GetLocation(), T.GetScale3D().Z, Radio, Hundir, EnterradoMax, Z))
			{
				if (!bCambio)
				{
					Modify();
					G->Modify();
					bCambio = true;
				}
				T.SetLocation(FVector(T.GetLocation().X, T.GetLocation().Y, Z));
				G->SetInstanceTransform(Id, T, true);
				++Movidos;
			}
		}
		if (bCambio)
		{
			G->MarkRenderStateDirty();
		}
	}
	Caja = FBox(ForceInit);
	return Movidos;
}

int32 AArbolesCelda::CambiarDistanciaArboles(float DistanciaInicioDesvanecer, float DistanciaFin, float SoloSiFinMayorQue)
{
	int32 Cambiados = 0;
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (!G || EsLejano(G) || G->ComponentHasTag(EtiquetaSoloChoque) || (float)G->InstanceEndCullDistance <= SoloSiFinMayorQue)
		{
			continue;
		}
		Modify();
		G->Modify();
		G->SetCullDistances((int32)DistanciaInicioDesvanecer, (int32)DistanciaFin);
		++Cambiados;
	}
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		int32 Inicio = 0, Fin = 0;
		if (G)
		{
			G->GetCullDistances(Inicio, Fin);
		}
		if (!G || (float)Fin <= SoloSiFinMayorQue)
		{
			continue;
		}
		Modify();
		G->Modify();
		G->SetCullDistances((int32)DistanciaInicioDesvanecer, (int32)DistanciaFin);
		++Cambiados;
	}
	CalcularDistanciaDibujo();
	return Cambiados;
}

void AArbolesCelda::CalcularDistanciaDibujo()
{
	float MaxCull = 0.f;
	DistanciaLejos = 0.f;
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (EsLejano(G))
		{
			DistanciaLejos = FMath::Max(DistanciaLejos, (float)G->InstanceEndCullDistance + MargenDibujo);
		}
		else if (G)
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
		if (G && !G->ComponentHasTag(EtiquetaSoloChoque) && !EsLejano(G))
		{
			G->SetVisibility(bVisible);
		}
	}
	bool bHayEsqueleto = false;
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		if (G)
		{
			G->SetVisibility(bVisible);
			if (bVisible)
			{
				// Tick encendido un momento: manda la postura de los huesos (ver ApagarTick)
				G->PrimaryComponentTick.bCanEverTick = true;
				G->SetComponentTickEnabled(true);
				G->RefreshBoneTransforms();
				bHayEsqueleto = true;
			}
			else
			{
				G->SetComponentTickEnabled(false);
			}
		}
	}
	UWorld* Mundo = GetWorld();
	if (bHayEsqueleto && Mundo && Mundo->IsGameWorld())
	{
		Mundo->GetTimerManager().SetTimer(TemporizadorEsqueleto, this, &AArbolesCelda::ApagarTickEsqueleto, 1.5f, false);
	}
}

void AArbolesCelda::ApagarTickEsqueleto()
{
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		if (G)
		{
			G->SetComponentTickEnabled(false);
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
			// Los lejanos usan el desplazamiento de vertices para encogerse de cerca: siempre activo
			G->WorldPositionOffsetDisableDistance = EsLejano(G) ? 0 : DistanciaViento;
			G->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		ApagarTick(G);
	}
	PonerVisible(false);
	PonerVisibleLejos(false);
	CalcularDistanciaDibujo();
	bDibujado = false;
	bDibujadoLejos = false;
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
			// Los lejanos usan el desplazamiento de vertices para encogerse de cerca: siempre activo
			G->WorldPositionOffsetDisableDistance = EsLejano(G) ? 0 : DistanciaViento;
			G->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		ApagarTick(G);
	}
	PonerVisible(false);
	PonerVisibleLejos(false);
	CalcularDistanciaDibujo();
	bDibujado = false;
	bDibujadoLejos = false;
}

void AArbolesCelda::ActualizarEditor(bool bHayPunto, const FVector& Punto)
{
	if (!bPreparadoEditor)
	{
		return;
	}
	bool bDibujar = false;
	bool bLejos = false;
	if (bHayPunto)
	{
		if (!Caja.IsValid)
		{
			CalcularCaja();
		}
		const float Dist = FVector::Dist2D(Caja.GetClosestPointTo(Punto), Punto);
		bDibujar = Dist < DistanciaDibujo;
		bLejos = Dist < DistanciaLejos;
	}
	if (bDibujar != bDibujado)
	{
		bDibujado = bDibujar;
		PonerVisible(bDibujar);
	}
	if (bLejos != bDibujadoLejos)
	{
		bDibujadoLejos = bLejos;
		PonerVisibleLejos(bLejos);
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
	GetWorldTimerManager().ClearTimer(TemporizadorEsqueleto);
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
	const bool bLejos = Dist < DistanciaLejos;
	if (bLejos != bDibujadoLejos)
	{
		bDibujadoLejos = bLejos;
		PonerVisibleLejos(bLejos);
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

void AArbolesCelda::PonerVisibleLejos(bool bVisible)
{
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (EsLejano(G))
		{
			G->SetVisibility(bVisible);
		}
	}
}

void AArbolesCelda::BorrarLejanos()
{
	bool bHay = false;
	for (int32 i = Grupos.Num() - 1; i >= 0; --i)
	{
		UHierarchicalInstancedStaticMeshComponent* G = Grupos[i];
		if (EsLejano(G))
		{
			if (!bHay)
			{
				Modify();
				bHay = true;
			}
			RemoveInstanceComponent(G);
			G->DestroyComponent();
			Grupos.RemoveAt(i);
			if (ColisionDeseada.IsValidIndex(i))
			{
				ColisionDeseada.RemoveAt(i);
			}
		}
	}
	if (bHay)
	{
		CalcularDistanciaDibujo();
	}
}

int32 AArbolesCelda::CrearLejanos(const TMap<FString, UStaticMesh*>& Tabla, float DistanciaInicio, float DistanciaFin, int32 UnoDeCada)
{
	BorrarLejanos();
	ApuntarColision();
	UnoDeCada = FMath::Max(1, UnoDeCada);
	// Con menos copias, cada una algo mas ancha para tapar lo mismo
	const float Ensanche = UnoDeCada == 1 ? 1.f : 0.85f * FMath::Sqrt((float)UnoDeCada);
	TMap<UStaticMesh*, TArray<FTransform>> PorMalla;

	auto Buscar = [&Tabla](const UObject* Modelo) -> UStaticMesh*
	{
		const FString Ruta = Modelo ? Modelo->GetPathName() : FString();
		for (const TPair<FString, UStaticMesh*>& P : Tabla)
		{
			if (P.Value && Ruta.Contains(P.Key))
			{
				return P.Value;
			}
		}
		return nullptr;
	};
	auto Anadir = [&](UStaticMesh* Simple, const FBox& B, const FTransform& T)
	{
		const FVector S = T.GetScale3D();
		const FRotator Giro(0.f, T.Rotator().Yaw, 0.f);
		const FVector C = B.GetCenter();
		const FVector E = B.GetExtent();
		const double Ancho = FMath::Max(E.X, E.Y) * 2.0 * Ensanche * FMath::Abs(S.X);
		const double Alto = (B.Max.Z - FMath::Max(B.Min.Z, 0.0)) * FMath::Abs(S.Z);
		if (Ancho < 50.0 || Alto < 100.0)
		{
			return;  // arbolitos: de lejos no se notan
		}
		const FVector Pos = T.GetLocation() + Giro.RotateVector(FVector(C.X * S.X, C.Y * S.Y, 0.0));
		PorMalla.FindOrAdd(Simple).Add(FTransform(Giro, Pos, FVector(Ancho / 100.0, Ancho / 100.0, Alto / 100.0)));
	};

	int32 Contador = 0;
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (!G || G->ComponentHasTag(EtiquetaSoloChoque) || EsLejano(G) || !G->GetStaticMesh())
		{
			continue;
		}
		UStaticMesh* Simple = Buscar(G->GetStaticMesh());
		if (!Simple)
		{
			continue;
		}
		const FBox B = G->GetStaticMesh()->GetBoundingBox();
		for (int32 i = 0; i < G->GetInstanceCount(); ++i)
		{
			FTransform T;
			if ((Contador++ % UnoDeCada) == 0 && G->GetInstanceTransform(i, T, true))
			{
				Anadir(Simple, B, T);
			}
		}
	}
	for (UInstancedSkinnedMeshComponent* G : GruposEsqueleto)
	{
		if (!G || !G->GetSkinnedAsset())
		{
			continue;
		}
		UStaticMesh* Simple = Buscar(G->GetSkinnedAsset());
		if (!Simple)
		{
			continue;
		}
		const FBox B = G->GetSkinnedAsset()->GetBounds().GetBox();
		const FTransform Comp = G->GetComponentTransform();
		for (const FSkinnedMeshInstanceData& D : G->GetInstanceData())
		{
			if ((Contador++ % UnoDeCada) == 0)
			{
				Anadir(Simple, B, FTransform(D.Transform) * Comp);
			}
		}
	}

	int32 Total = 0;
	for (TPair<UStaticMesh*, TArray<FTransform>>& P : PorMalla)
	{
		const int32 Antes = Grupos.Num();
		AnadirInstancias(P.Key, P.Value, DistanciaInicio, DistanciaFin, false);
		Total += P.Value.Num();
		for (int32 i = Antes; i < Grupos.Num(); ++i)
		{
			UHierarchicalInstancedStaticMeshComponent* G = Grupos[i];
			G->ComponentTags.AddUnique(EtiquetaLejano);
			G->SetCastShadow(false);
			G->bVisibleInRayTracing = false;
			G->WorldPositionOffsetDisableDistance = 0;
		}
	}
	CalcularDistanciaDibujo();
	bDibujadoLejos = true;
	PonerVisibleLejos(true);
	return Total;
}
