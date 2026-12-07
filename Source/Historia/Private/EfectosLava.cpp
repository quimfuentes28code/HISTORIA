#include "EfectosLava.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

namespace EfectosLavaDatos
{
	const FName EtiquetaLava(TEXT("LavaLiquida"));
	constexpr int32 MaxFuego = 110;
	constexpr int32 MaxLava = 90;
	// Los planos y esferas basicos de Unreal miden 100 cm
	constexpr double TamanoMalla = 100.0;
	constexpr float TipoLlama = 0.f;
	constexpr float TipoChispa = 1.f;
	constexpr float TipoBurbuja = 0.f;
	constexpr float TipoGota = 1.f;

	FTransform Escondida()
	{
		return FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector);
	}
}

UEfectosLava::UEfectosLava()
{
	PrimaryComponentTick.bCanEverTick = true;
	// Despues de moverse y animarse: las llamas salen de donde estan los pies en este fotograma
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plano(TEXT("/Engine/BasicShapes/Plane.Plane"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Esfera(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> MFuego(TEXT("/Game/GranContinente/Lava/M_FuegoPies.M_FuegoPies"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> MBurbuja(TEXT("/Game/GranContinente/Lava/M_LavaBurbuja.M_LavaBurbuja"));
	MallaPlano = Plano.Object;
	MallaEsfera = Esfera.Object;
	MaterialFuego = MFuego.Object;
	MaterialBurbuja = MBurbuja.Object;
}

bool UEfectosLava::EsLava(const UPrimitiveComponent* Componente)
{
	return Componente && Componente->GetOwner() && Componente->GetOwner()->ActorHasTag(EfectosLavaDatos::EtiquetaLava);
}

UInstancedStaticMeshComponent* UEfectosLava::CrearPiezas(UStaticMesh* Malla, UMaterialInterface* Material, int32 Cuantas, int32 Datos)
{
	if (!Malla || !Material)
	{
		return nullptr;
	}
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(GetOwner());
	C->SetupAttachment(GetOwner()->GetRootComponent());
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->SetStaticMesh(Malla);
	C->SetMaterial(0, Material);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->SetCanEverAffectNavigation(false);
	C->SetNumCustomDataFloats(Datos);
	C->RegisterComponent();
	TArray<FTransform> Iniciales;
	Iniciales.Init(EfectosLavaDatos::Escondida(), Cuantas);
	C->AddInstances(Iniciales, false, false);
	C->SetVisibility(false);
	return C;
}

void UEfectosLava::BeginPlay()
{
	Super::BeginPlay();
	PiezasFuego.SetNum(EfectosLavaDatos::MaxFuego);
	PiezasLava.SetNum(EfectosLavaDatos::MaxLava);
	Llamas = CrearPiezas(MallaPlano, MaterialFuego, EfectosLavaDatos::MaxFuego, 3);
	Esferas = CrearPiezas(MallaEsfera, MaterialBurbuja, EfectosLavaDatos::MaxLava, 2);

	Luz = NewObject<UPointLightComponent>(GetOwner());
	Luz->SetupAttachment(GetOwner()->GetRootComponent());
	Luz->SetRelativeLocation(FVector(0.0, 0.0, -60.0));
	Luz->SetIntensityUnits(ELightUnits::Candelas);
	Luz->SetIntensity(0.f);
	Luz->SetLightColor(FLinearColor(1.f, 0.38f, 0.08f));
	Luz->SetAttenuationRadius(520.f);
	Luz->SetSourceRadius(18.f);
	Luz->SetCastShadows(false);
	Luz->SetVisibility(false);
	Luz->RegisterComponent();
}

void UEfectosLava::PonerPies(const FVector& Izquierdo, const FVector& Derecho, bool bEnLava)
{
	Pies[0] = Izquierdo;
	Pies[1] = Derecho;
	bPisandoLava = bEnLava;
}

UEfectosLava::FPieza* UEfectosLava::Libre(TArray<FPieza>& Lista)
{
	return Lista.FindByPredicate([](const FPieza& P) { return P.Vida <= 0.f; });
}

void UEfectosLava::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const float Dt = FMath::Min(DeltaTime, 0.1f);
	ActualizarFuego(Dt);
	ActualizarBurbujas(Dt);
	PiesAntes[0] = Pies[0];
	PiesAntes[1] = Pies[1];
}

void UEfectosLava::ActualizarFuego(float Dt)
{
	using namespace EfectosLavaDatos;
	if (bPisandoLava)
	{
		Fuego = FMath::Min(1.f, Fuego + Dt * 6.f);
	}
	else
	{
		Fuego = FMath::Max(0.f, Fuego - Dt / FMath::Max(0.05f, SegundosApagarse));
	}
	if (Luz)
	{
		const float T = GetWorld()->GetTimeSeconds();
		const float Temblor = 0.78f + 0.22f * FMath::PerlinNoise1D(T * 9.f) + 0.12f * FMath::PerlinNoise1D(T * 23.f + 5.f);
		Luz->SetVisibility(Fuego > 0.01f);
		Luz->SetIntensity(26.f * Fuego * Temblor);
	}
	if (!Llamas || (Fuego <= 0.f && !bFuegoVisible))
	{
		return;
	}

	// Llamas nuevas, repartidas por el camino que ha hecho cada pie desde el fotograma anterior
	DeudaLlamas += LlamasPorSegundo * 2.f * Fuego * Dt;
	while (DeudaLlamas >= 1.f)
	{
		DeudaLlamas -= 1.f;
		FPieza* P = Libre(PiezasFuego);
		if (!P)
		{
			DeudaLlamas = 0.f;
			break;
		}
		const int32 Pie = FMath::RandBool() ? 1 : 0;
		const bool bSeguido = FVector::DistSquared(PiesAntes[Pie], Pies[Pie]) < FMath::Square(150.0);
		const FVector Base = bSeguido ? FMath::Lerp(PiesAntes[Pie], Pies[Pie], (double)FMath::FRand()) : Pies[Pie];
		const FVector Arrastre = bSeguido ? (Pies[Pie] - PiesAntes[Pie]) / FMath::Max(Dt, 0.001f) : FVector::ZeroVector;
		*P = FPieza();
		P->Tipo = FMath::FRand() < 0.16f ? TipoChispa : TipoLlama;
		P->Semilla = FMath::FRand();
		const bool bChispa = P->Tipo == TipoChispa;
		P->Pos = Base + FVector(FMath::FRandRange(-11.0, 11.0), FMath::FRandRange(-11.0, 11.0), FMath::FRandRange(-10.0, 4.0));
		P->Vel = bChispa
			? FVector(FMath::FRandRange(-70.0, 70.0), FMath::FRandRange(-70.0, 70.0), FMath::FRandRange(130.0, 300.0))
			: FVector(FMath::FRandRange(-14.0, 14.0), FMath::FRandRange(-14.0, 14.0), FMath::FRandRange(35.0, 80.0));
		P->Vel += FVector(Arrastre.X, Arrastre.Y, 0.0) * 0.15;
		P->Vida = bChispa ? FMath::FRandRange(0.5f, 1.0f) : FMath::FRandRange(0.35f, 0.65f);
		P->Tamano = bChispa ? FMath::FRandRange(1.6f, 3.4f) : FMath::FRandRange(26.f, 52.f) * (0.55f + 0.45f * Fuego);
	}

	// Cada llama es una tarjeta que mira a la camara, siempre de pie
	FVector Ojo = GetOwner()->GetActorLocation() + FVector(-300.0, 0.0, 0.0);
	const APawn* Peon = Cast<APawn>(GetOwner());
	const APlayerController* PC = Peon ? Cast<APlayerController>(Peon->GetController()) : nullptr;
	if (PC && PC->PlayerCameraManager)
	{
		Ojo = PC->PlayerCameraManager->GetCameraLocation();
	}

	bool bAlguna = false;
	Transformaciones.Reset(MaxFuego);
	for (int32 i = 0; i < PiezasFuego.Num(); ++i)
	{
		FPieza& P = PiezasFuego[i];
		P.Edad += Dt;
		if (P.Vida <= 0.f || P.Edad >= P.Vida)
		{
			P.Vida = 0.f;
			FTransform T = Escondida();
			T.SetLocation(GetOwner()->GetActorLocation());  // junto al personaje: la caja del conjunto no crece
			Transformaciones.Add(T);
			continue;
		}
		bAlguna = true;
		const bool bChispa = P.Tipo == TipoChispa;
		P.Vel.Z += (bChispa ? -260.0 : 60.0) * Dt;
		P.Pos += P.Vel * Dt;
		const float K = P.Edad / P.Vida;
		const FVector Hacia = (Ojo - P.Pos).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		// Plano de Unreal: X = ancho, -Y = arriba de la llama, Z = hacia la camara
		const FVector Arriba = (FVector::UpVector - Hacia * Hacia.Z * 0.6).GetSafeNormal();
		const FMatrix Ejes = FRotationMatrix::MakeFromZY(Hacia, -Arriba);
		const double Alto = P.Tamano * (bChispa ? 1.0 : 1.0 + 0.5 * K);
		const double Ancho = P.Tamano * (bChispa ? 1.0 : 0.62);
		const FVector Centro = bChispa ? P.Pos : P.Pos + Arriba * Alto * 0.42;
		Transformaciones.Add(FTransform(Ejes.ToQuat(), Centro, FVector(Ancho, Alto, 1.0) / TamanoMalla));
		const float Datos[3] = {K, P.Semilla, P.Tipo};
		Llamas->SetCustomData(i, MakeArrayView(Datos, 3), false);
	}
	Llamas->BatchUpdateInstancesTransforms(0, Transformaciones, true, true, true);
	if (bAlguna != bFuegoVisible)
	{
		bFuegoVisible = bAlguna;
		Llamas->SetVisibility(bAlguna);
	}
}

void UEfectosLava::ActualizarBurbujas(float Dt)
{
	using namespace EfectosLavaDatos;
	if (!Esferas)
	{
		return;
	}
	SinLava += Dt;
	// Si no hay lava cerca, solo se tantea unas pocas veces por segundo
	DeudaBurbujas = FMath::Min(4.f, DeudaBurbujas + (SinLava < 4.f ? BurbujasPorSegundo * 1.5f : 3.f) * Dt);
	const FVector Centro = GetOwner()->GetActorLocation();
	while (DeudaBurbujas >= 1.f)
	{
		DeudaBurbujas -= 1.f;
		FPieza* P = Libre(PiezasLava);
		if (!P)
		{
			break;
		}
		const double Angulo = FMath::FRandRange(0.0, 2.0 * UE_DOUBLE_PI);
		const double Radio = FMath::Lerp(130.0, (double)RadioBurbujas, FMath::Pow((double)FMath::FRand(), 0.8));
		const FVector Punto = Centro + FVector(FMath::Cos(Angulo) * Radio, FMath::Sin(Angulo) * Radio, 0.0);
		FHitResult Golpe;
		FCollisionQueryParams Param(SCENE_QUERY_STAT(HistoriaBurbujas), false, GetOwner());
		if (!GetWorld()->LineTraceSingleByChannel(Golpe, Punto + FVector(0.0, 0.0, 900.0), Punto - FVector(0.0, 0.0, 1800.0), ECC_Pawn, Param)
			|| !EsLava(Golpe.GetComponent()))
		{
			continue;
		}
		SinLava = 0.f;
		*P = FPieza();
		P->Tipo = TipoBurbuja;
		P->Pos = Golpe.ImpactPoint;
		P->Normal = Golpe.ImpactNormal;
		P->Vida = FMath::FRandRange(1.3f, 2.6f);
		P->Tamano = FMath::Lerp(9.f, 48.f, FMath::Square(FMath::FRand()));
		P->Semilla = FMath::FRand();
	}

	bool bAlguna = false;
	TArray<FPieza, TInlineAllocator<8>> Reventadas;
	for (FPieza& P : PiezasLava)
	{
		if (P.Vida <= 0.f)
		{
			continue;
		}
		P.Edad += Dt;
		if (P.Tipo == TipoGota)
		{
			P.Vel.Z -= 980.0 * Dt;
			P.Pos += P.Vel * Dt;
		}
		if (P.Edad >= P.Vida)
		{
			if (P.Tipo == TipoBurbuja && Reventadas.Num() < 8)
			{
				Reventadas.Add(P);
			}
			P.Vida = 0.f;
		}
	}
	// Al reventar, salpica unas gotas que vuelven a caer
	for (const FPieza& B : Reventadas)
	{
		const int32 Cuantas = 2 + FMath::RoundToInt32(B.Tamano / 11.f);
		for (int32 k = 0; k < Cuantas; ++k)
		{
			FPieza* G = Libre(PiezasLava);
			if (!G)
			{
				break;
			}
			*G = FPieza();
			G->Tipo = TipoGota;
			const double A = FMath::FRandRange(0.0, 2.0 * UE_DOUBLE_PI);
			const double Fuerza = 45.0 + B.Tamano * 2.2;
			G->Pos = B.Pos + B.Normal * B.Tamano * 0.5 + FVector(FMath::Cos(A), FMath::Sin(A), 0.0) * B.Tamano * 0.6;
			G->Vel = FVector(FMath::Cos(A) * Fuerza, FMath::Sin(A) * Fuerza, FMath::FRandRange(1.3, 2.4) * Fuerza);
			// El tiempo justo de subir y volver a la superficie
			G->Vida = (float)(2.0 * G->Vel.Z / 980.0) + 0.06f;
			G->Tamano = FMath::FRandRange(1.6f, 4.2f) * (0.6f + B.Tamano / 48.f);
			G->Semilla = FMath::FRand();
		}
	}

	Transformaciones.Reset(MaxLava);
	for (int32 i = 0; i < PiezasLava.Num(); ++i)
	{
		const FPieza& P = PiezasLava[i];
		if (P.Vida <= 0.f)
		{
			FTransform T = Escondida();
			T.SetLocation(Centro);
			Transformaciones.Add(T);
			continue;
		}
		bAlguna = true;
		const float K = P.Edad / P.Vida;
		float Calor = 0.85f;
		if (P.Tipo == TipoGota)
		{
			Calor = 0.95f - 0.35f * K;
			Transformaciones.Add(FTransform(FQuat::Identity, P.Pos, FVector(2.0 * P.Tamano / TamanoMalla)));
		}
		else
		{
			// Crece deprisa al principio, tiembla, y justo antes de reventar se aplasta y se aclara
			const float Crece = 1.f - FMath::Cube(1.f - FMath::Min(1.f, K * 1.15f));
			const float Final = FMath::SmoothStep(0.86f, 1.f, K);
			const float Tiembla = 1.f + 0.035f * FMath::Sin(P.Edad * 17.f + P.Semilla * 20.f) * K;
			const double R = P.Tamano * Crece;
			const double Lado = R * (Tiembla + 0.22 * Final);
			const FVector Esc(Lado, Lado, R * (0.85 / Tiembla - 0.25 * Final));
			Calor = 0.62f + 0.35f * Final;
			Transformaciones.Add(FTransform(FRotationMatrix::MakeFromZ(P.Normal).ToQuat(), P.Pos - P.Normal * R * 0.22, Esc * (2.0 / TamanoMalla)));
		}
		const float Datos[2] = {Calor, P.Semilla};
		Esferas->SetCustomData(i, MakeArrayView(Datos, 2), false);
	}
	if (bAlguna || bLavaVisible)
	{
		Esferas->BatchUpdateInstancesTransforms(0, Transformaciones, true, true, true);
	}
	if (bAlguna != bLavaVisible)
	{
		bLavaVisible = bAlguna;
		Esferas->SetVisibility(bAlguna);
	}
}
