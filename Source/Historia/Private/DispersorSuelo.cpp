#include "DispersorSuelo.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "DatosDispersion.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "LandscapeProxy.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

ADispersorSuelo::ADispersorSuelo()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.0f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void ADispersorSuelo::BeginPlay()
{
	Super::BeginPlay();
	if (!Datos || !CargarCapas())
	{
		UE_LOG(LogTemp, Warning, TEXT("DispersorSuelo: sin datos o sin mapa de capas; no se pone cesped ni piedras"));
		SetActorTickEnabled(false);
		return;
	}
	for (int32 i = 0; i < Datos->Variedades.Num(); ++i)
	{
		const FVariedadDispersa& V = Datos->Variedades[i];
		if (V.Malla && V.Densidad > 0.0f)
		{
			VariedadesGrupo[FMath::Clamp(V.Grupo, 0, 1)].Add(i);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("DispersorSuelo: %d variedades cerca, %d lejos, capas %d x %d"),
		VariedadesGrupo[0].Num(), VariedadesGrupo[1].Num(), AnchoCapas, AltoCapas);
}

bool ADispersorSuelo::CargarCapas()
{
	const FString Ruta = FPaths::Combine(FPaths::ProjectContentDir(), Datos->ArchivoCapas);
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *Ruta) || Bytes.Num() < 16 || FMemory::Memcmp(Bytes.GetData(), "HSC1", 4) != 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("DispersorSuelo: no puedo leer %s (ejecuta Tools/generador_mapa/datos_suelo.py)"), *Ruta);
		return false;
	}
	int32 Cabecera[3];
	FMemory::Memcpy(Cabecera, Bytes.GetData() + 4, 12);
	AnchoCapas = Cabecera[0];
	AltoCapas = Cabecera[1];
	const int64 Esperado = 16 + int64(AnchoCapas) * AltoCapas * 4;
	if (Cabecera[2] != 4 || AnchoCapas <= 0 || AltoCapas <= 0 || Bytes.Num() < Esperado)
	{
		UE_LOG(LogTemp, Warning, TEXT("DispersorSuelo: el archivo de capas %s no es valido"), *Ruta);
		return false;
	}
	Capas.Append(Bytes.GetData() + 16, int32(Esperado - 16));
	return true;
}

FVector4 ADispersorSuelo::PesosEn(double X, double Y) const
{
	// Igual que el material del terreno: u = (X - esquina) / tamano, fila 0 en la esquina (Y minima)
	const double U = (X - Datos->Esquina.X) / Datos->Tamano.X * AnchoCapas - 0.5;
	const double V = (Y - Datos->Esquina.Y) / Datos->Tamano.Y * AltoCapas - 0.5;
	const int32 X0 = FMath::Clamp(FMath::FloorToInt32(U), 0, AnchoCapas - 1);
	const int32 Y0 = FMath::Clamp(FMath::FloorToInt32(V), 0, AltoCapas - 1);
	const int32 X1 = FMath::Min(X0 + 1, AnchoCapas - 1);
	const int32 Y1 = FMath::Min(Y0 + 1, AltoCapas - 1);
	const float Fx = FMath::Clamp(float(U - FMath::FloorToDouble(U)), 0.0f, 1.0f);
	const float Fy = FMath::Clamp(float(V - FMath::FloorToDouble(V)), 0.0f, 1.0f);
	auto Leer = [this](int32 Px, int32 Py)
	{
		const uint8* P = Capas.GetData() + (int64(Py) * AnchoCapas + Px) * 4;
		return FVector4(P[0], P[1], P[2], P[3]) / 255.0;
	};
	const FVector4 Arriba = Leer(X0, Y0) * (1.0f - Fx) + Leer(X1, Y0) * Fx;
	const FVector4 Abajo = Leer(X0, Y1) * (1.0f - Fx) + Leer(X1, Y1) * Fx;
	return Arriba * (1.0f - Fy) + Abajo * Fy;
}

void ADispersorSuelo::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* Pc = GetWorld()->GetFirstPlayerController();
	if (!Pc || !Pc->PlayerCameraManager)
	{
		return;
	}
	const FVector Camara = Pc->PlayerCameraManager->GetCameraLocation();
	ActualizarGrupo(0, Camara);
	ActualizarGrupo(1, Camara);
}

void ADispersorSuelo::ActualizarGrupo(int32 Grupo, const FVector& Camara)
{
	if (VariedadesGrupo[Grupo].Num() == 0)
	{
		return;
	}
	const double T = Grupo == 0 ? Datos->TamanoTrozo.X : Datos->TamanoTrozo.Y;
	const double R = Grupo == 0 ? Datos->Radio.X : Datos->Radio.Y;
	TMap<FIntPoint, FTrozo>& Mapa = Trozos[Grupo];

	// Borrar los trozos que se han quedado lejos (con margen, para no crear y borrar sin parar)
	for (auto It = Mapa.CreateIterator(); It; ++It)
	{
		const FVector2D Centro((It.Key().X + 0.5) * T, (It.Key().Y + 0.5) * T);
		if (FVector2D::Distance(Centro, FVector2D(Camara)) > R * 1.3 + T)
		{
			BorrarTrozo(It.Value());
			It.RemoveCurrent();
		}
	}

	// Crear el trozo que falte mas cercano (solo uno por fotograma)
	const int32 N = FMath::CeilToInt32(R / T);
	const FIntPoint Base(FMath::FloorToInt32(Camara.X / T), FMath::FloorToInt32(Camara.Y / T));
	double MejorDist = TNumericLimits<double>::Max();
	FIntPoint Mejor;
	bool bHay = false;
	for (int32 Dy = -N; Dy <= N; ++Dy)
	{
		for (int32 Dx = -N; Dx <= N; ++Dx)
		{
			const FIntPoint Celda(Base.X + Dx, Base.Y + Dy);
			if (Mapa.Contains(Celda))
			{
				continue;
			}
			const FVector2D Centro((Celda.X + 0.5) * T, (Celda.Y + 0.5) * T);
			const double D = FVector2D::Distance(Centro, FVector2D(Camara));
			if (D <= R + T * 0.7 && D < MejorDist)
			{
				MejorDist = D;
				Mejor = Celda;
				bHay = true;
			}
		}
	}
	if (bHay)
	{
		CrearTrozo(Grupo, Mejor);
	}
}

void ADispersorSuelo::CrearTrozo(int32 Grupo, const FIntPoint& Celda)
{
	FTrozo& Trozo = Trozos[Grupo].Add(Celda);
	const double T = Grupo == 0 ? Datos->TamanoTrozo.X : Datos->TamanoTrozo.Y;
	const double X0 = Celda.X * T;
	const double Y0 = Celda.Y * T;
	FRandomStream Azar(HashCombine(GetTypeHash(Celda), uint32(Grupo * 7919 + 13)));
	const double AreaM2 = (T / 100.0) * (T / 100.0);

	FCollisionQueryParams Params(SCENE_QUERY_STAT(DispersorSuelo), false);
	const FCollisionObjectQueryParams Objetos(ECC_WorldStatic);

	for (const int32 Indice : VariedadesGrupo[Grupo])
	{
		const FVariedadDispersa& V = Datos->Variedades[Indice];
		const int32 Intentos = FMath::RoundToInt32(V.Densidad * AreaM2);
		TArray<FTransform> Transformadas;
		for (int32 i = 0; i < Intentos; ++i)
		{
			const double X = X0 + Azar.FRand() * T;
			const double Y = Y0 + Azar.FRand() * T;
			const float Peso = FMath::Clamp(float(Dot4(PesosEn(X, Y), V.Capas)), 0.0f, 1.0f);
			const float Tirada = Azar.FRand();
			const float Escala = Azar.FRandRange(V.EscalaMin, V.EscalaMax);
			const float Giro = Azar.FRandRange(0.0f, 360.0f);
			if (Tirada >= Peso)
			{
				continue;
			}
			FHitResult Hit;
			if (!GetWorld()->LineTraceSingleByObjectType(Hit, FVector(X, Y, 500000.0), FVector(X, Y, -100000.0), Objetos, Params)
				|| !Cast<ALandscapeProxy>(Hit.GetActor()))
			{
				continue;  // sin suelo o encima de un arbol / roca grande
			}
			if (Hit.ImpactNormal.Z < V.NormalMinima || Hit.ImpactPoint.Z < 30.0)
			{
				continue;  // demasiada pendiente, o en la orilla del mar
			}
			const FVector Arriba = FMath::Lerp(FVector::UpVector, FVector(Hit.ImpactNormal), V.Inclinar).GetSafeNormal();
			const FQuat Giros = FQuat::FindBetweenNormals(FVector::UpVector, Arriba) * FQuat(FVector::UpVector, FMath::DegreesToRadians(Giro));
			const FVector Pos = Hit.ImpactPoint - Arriba * (V.Hundir * Escala);
			Transformadas.Add(FTransform(Giros, Pos, FVector(Escala)));
		}
		if (Transformadas.Num() == 0)
		{
			continue;
		}
		UInstancedStaticMeshComponent* Ism = NewObject<UInstancedStaticMeshComponent>(this);
		Ism->SetMobility(EComponentMobility::Movable);
		Ism->SetStaticMesh(V.Malla);
		Ism->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Ism->SetCastShadow(V.bSombra);
		Ism->bAffectDistanceFieldLighting = false;
		Ism->SetCullDistances(int32(V.Distancia * 0.75f), int32(V.Distancia));
		Ism->SetCachedMaxDrawDistance(V.Distancia * 1.1f);
		Ism->SetupAttachment(RootComponent);
		Ism->RegisterComponent();
		Ism->AddInstances(Transformadas, false, true);
		Trozo.Componentes.Add(Ism);
	}
}

void ADispersorSuelo::BorrarTrozo(FTrozo& Trozo)
{
	for (UInstancedStaticMeshComponent* Ism : Trozo.Componentes)
	{
		if (Ism)
		{
			Ism->DestroyComponent();
		}
	}
	Trozo.Componentes.Reset();
}
