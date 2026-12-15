#include "DispersorSuelo.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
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
	CargarMascara();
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

void ADispersorSuelo::CargarMascara()
{
	// Cada archivo: "HSM1", lado (int32), x, y y tamano en cm desde la esquina del mapa (double), y un byte por celda
	const FString Carpeta = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("DatosJuego"));
	TArray<FString> Archivos;
	IFileManager::Get().FindFiles(Archivos, *FPaths::Combine(Carpeta, TEXT("suelo_*.bin")), true, false);
	Archivos.Sort();
	for (const FString& Nombre : Archivos)
	{
		if (Nombre.Equals(TEXT("suelo_capas.bin"), ESearchCase::IgnoreCase))
		{
			continue;   // son los pesos de las capas, no una mascara
		}
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *FPaths::Combine(Carpeta, Nombre), FILEREAD_Silent) || Bytes.Num() < 32 ||
			FMemory::Memcmp(Bytes.GetData(), "HSM1", 4) != 0)
		{
			continue;
		}
		int32 Lado = 0;
		double Caja[3];
		FMemory::Memcpy(&Lado, Bytes.GetData() + 4, 4);
		FMemory::Memcpy(Caja, Bytes.GetData() + 8, 24);
		if (Lado <= 0 || Lado > 16384 || Caja[2] <= 0.0 || int64(Bytes.Num()) < 32 + int64(Lado) * Lado)
		{
			continue;
		}
		FMascaraSuelo& M = Mascaras.AddDefaulted_GetRef();
		M.Datos.Append(Bytes.GetData() + 32, Lado * Lado);
		M.Lado = Lado;
		M.Origen = FVector2D(Datos->Esquina.X + Caja[0], Datos->Esquina.Y + Caja[1]);
		M.Tamano = Caja[2];
	}
}

float ADispersorSuelo::MascaraEn(double X, double Y) const
{
	float Valor = 1.0f;
	for (const FMascaraSuelo& M : Mascaras)
	{
		const int32 I = FMath::FloorToInt32((X - M.Origen.X) / M.Tamano * M.Lado);
		const int32 J = FMath::FloorToInt32((Y - M.Origen.Y) / M.Tamano * M.Lado);
		if (I >= 0 && J >= 0 && I < M.Lado && J < M.Lado)
		{
			Valor = FMath::Min(Valor, M.Datos[J * M.Lado + I] / 255.0f);
		}
	}
	return Valor;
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

	// Crear trozos (el que falte mas cercano de los dos grupos) hasta gastar el presupuesto del fotograma
	const double Inicio = FPlatformTime::Seconds();
	for (int32 Vuelta = 0; Vuelta < 64; ++Vuelta)
	{
		FIntPoint Falta[2];
		double Dist[2] = {TNumericLimits<double>::Max(), TNumericLimits<double>::Max()};
		const bool bFalta0 = ActualizarGrupo(0, Camara, Falta[0], Dist[0]);
		const bool bFalta1 = ActualizarGrupo(1, Camara, Falta[1], Dist[1]);
		if (!bFalta0 && !bFalta1)
		{
			break;
		}
		// El grupo 1 (piedras) va en trozos grandes y se ve de mas lejos: se compara la distancia relativa al radio
		const double Rel0 = bFalta0 ? Dist[0] / Datos->Radio.X : TNumericLimits<double>::Max();
		const double Rel1 = bFalta1 ? Dist[1] / Datos->Radio.Y : TNumericLimits<double>::Max();
		const int32 Grupo = Rel0 <= Rel1 ? 0 : 1;
		CrearTrozo(Grupo, Falta[Grupo]);
		if ((FPlatformTime::Seconds() - Inicio) * 1000.0 > PresupuestoMs)
		{
			break;
		}
	}

	TiempoPiedras -= DeltaSeconds;
	if (TiempoPiedras <= 0.0f)
	{
		TiempoPiedras = 0.1f;
		const APawn* Jugador = Pc->GetPawn();
		ActualizarPiedras(Jugador ? Jugador->GetActorLocation() : Camara);
	}
}

bool ADispersorSuelo::ActualizarGrupo(int32 Grupo, const FVector& Camara, FIntPoint& OutFalta, double& OutDist)
{
	if (VariedadesGrupo[Grupo].Num() == 0)
	{
		return false;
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

	// El trozo que falte mas cercano
	const int32 N = FMath::CeilToInt32(R / T);
	const FIntPoint Base(FMath::FloorToInt32(Camara.X / T), FMath::FloorToInt32(Camara.Y / T));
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
			if (D <= R + T * 0.7 && D < OutDist)
			{
				OutDist = D;
				OutFalta = Celda;
				bHay = true;
			}
		}
	}
	return bHay;
}

void ADispersorSuelo::ActualizarPiedras(const FVector& Jugador)
{
	const double T = Datos->TamanoTrozo.Y;
	// Choques solo en los trozos de piedras cercanos (millones de choques a la vez serian muy caros)
	for (TPair<FIntPoint, FTrozo>& Par : Trozos[1])
	{
		const FVector2D Centro((Par.Key.X + 0.5) * T, (Par.Key.Y + 0.5) * T);
		const double D = FMath::Max(0.0, FVector2D::Distance(Centro, FVector2D(Jugador)) - T * 0.71);
		const bool bChoques = D < DistanciaChoquePiedras;
		if (bChoques != Par.Value.bChoques)
		{
			Par.Value.bChoques = bChoques;
			for (UInstancedStaticMeshComponent* Ism : Par.Value.Componentes)
			{
				if (Ism)
				{
					Ism->SetCollisionEnabled(bChoques ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
				}
			}
		}
		if (!bChoques || D > RadioSoltarPiedras)
		{
			continue;
		}
		// Piedras pequenas al lado del jugador: se sacan de las instancias y pasan a tener fisica
		for (UInstancedStaticMeshComponent* Ism : Par.Value.Componentes)
		{
			UStaticMesh* Malla = Ism ? Ism->GetStaticMesh() : nullptr;
			if (!Malla)
			{
				continue;
			}
			const double Radio0 = Malla->GetBounds().SphereRadius;
			for (int32 i = Ism->GetInstanceCount() - 1; i >= 0; --i)
			{
				FTransform Tr;
				if (!Ism->GetInstanceTransform(i, Tr, true))
				{
					continue;
				}
				const double Radio = Radio0 * Tr.GetScale3D().GetMax();
				if (Radio > RadioMaxPiedraSuelta || FVector::Dist(Tr.GetLocation(), Jugador) > RadioSoltarPiedras + Radio)
				{
					continue;
				}
				UStaticMeshComponent* Piedra = NewObject<UStaticMeshComponent>(this);
				Piedra->SetMobility(EComponentMobility::Movable);
				Piedra->SetStaticMesh(Malla);
				Piedra->SetWorldTransform(Tr);
				Piedra->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
				Piedra->SetCastShadow(true);
				Piedra->bAffectDistanceFieldLighting = false;
				Piedra->RegisterComponent();
				Piedra->SetSimulatePhysics(true);
				// Peso segun el tamano (una piedra no es una esfera llena: se cuenta algo mas de la mitad del radio)
				const double RadioM = Radio * 0.6 / 100.0;
				const float Kg = float(FMath::Max(2.0, 4.0 / 3.0 * PI * RadioM * RadioM * RadioM * DensidadPiedra));
				Piedra->SetMassOverrideInKg(NAME_None, Kg, true);
				Piedra->SetLinearDamping(0.4f);
				Piedra->SetAngularDamping(0.8f);
				Piedra->PutRigidBodyToSleep();
				Sueltas.Add(Piedra);
				Ism->RemoveInstance(i);
			}
		}
	}

	// Las piedras sueltas lejanas se borran (al volver, el trozo las vuelve a poner en su sitio)
	for (int32 i = Sueltas.Num() - 1; i >= 0; --i)
	{
		UStaticMeshComponent* P = Sueltas[i];
		if (!P || FVector::Dist2D(P->GetComponentLocation(), Jugador) > 15000.0 || (Sueltas.Num() > MaxPiedrasSueltas && i == 0))
		{
			if (P)
			{
				P->DestroyComponent();
			}
			Sueltas.RemoveAt(i);
		}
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

	// En los trozos de piedras se ignoran las piedras sueltas (con fisica) al buscar el suelo
	for (const int32 Indice : VariedadesGrupo[Grupo])
	{
		const FVariedadDispersa& V = Datos->Variedades[Indice];
		const int32 Intentos = FMath::RoundToInt32(V.Densidad * AreaM2);
		TArray<FTransform> Transformadas;
		for (int32 i = 0; i < Intentos; ++i)
		{
			const double X = X0 + Azar.FRand() * T;
			const double Y = Y0 + Azar.FRand() * T;
			const float Peso = FMath::Clamp(float(Dot4(PesosEn(X, Y), V.Capas)), 0.0f, 1.0f) * MascaraEn(X, Y);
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
		// Jerarquico: cada grupo de copias usa el detalle que toca segun la distancia (LOD)
		UInstancedStaticMeshComponent* Ism = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		Ism->SetMobility(EComponentMobility::Movable);
		Ism->SetStaticMesh(V.Malla);
		if (Grupo == 1)
		{
			// Piedras: solidas (los choques se activan solo de cerca, en ActualizarPiedras)
			Ism->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
		}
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
