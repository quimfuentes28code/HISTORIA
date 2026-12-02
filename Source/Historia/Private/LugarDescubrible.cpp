#include "LugarDescubrible.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HistoriaCharacter.h"
#include "HistoriaGameState.h"
#include "UObject/ConstructorHelpers.h"

ALugarDescubrible::ALugarDescubrible()
{
	PrimaryActorTick.bCanEverTick = true;

#if WITH_EDITORONLY_DATA
	// Con World Partition, los actores se cargan por zonas. Los lugares se mantienen siempre cargados
	// para que el marcador sepa cuantos hay en total.
	bIsSpatiallyLoaded = false;
#endif

	Zona = CreateDefaultSubobject<USphereComponent>(TEXT("Zona"));
	Zona->InitSphereRadius(RadioDescubrir);
	Zona->SetCollisionProfileName(TEXT("Trigger"));
	SetRootComponent(Zona);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> MallaCono(TEXT("/Engine/BasicShapes/Cone.Cone"));

	Marcador = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Marcador"));
	Marcador->SetupAttachment(Zona);
	Marcador->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Marcador->SetRelativeLocation(FVector(0.0, 0.0, 350.0));
	Marcador->SetRelativeRotation(FRotator(180.0, 0.0, 0.0));
	Marcador->SetRelativeScale3D(FVector(1.0, 1.0, 1.5));
	if (MallaCono.Succeeded())
	{
		Marcador->SetStaticMesh(MallaCono.Object);
	}

	Rotulo = CreateDefaultSubobject<UTextRenderComponent>(TEXT("Rotulo"));
	Rotulo->SetupAttachment(Zona);
	Rotulo->SetRelativeLocation(FVector(0.0, 0.0, 520.0));
	Rotulo->SetHorizontalAlignment(EHTA_Center);
	Rotulo->SetWorldSize(80.f);
	Rotulo->SetTextRenderColor(FColor(255, 220, 120));

	Nombre = FText::FromString(TEXT("Lugar"));
}

void ALugarDescubrible::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Zona->SetSphereRadius(RadioDescubrir);
	Rotulo->SetText(Nombre);
}

void ALugarDescubrible::BeginPlay()
{
	Super::BeginPlay();

	Zona->SetSphereRadius(RadioDescubrir);
	Rotulo->SetText(Nombre);
	Zona->OnComponentBeginOverlap.AddDynamic(this, &ALugarDescubrible::AlEntrar);

	if (AHistoriaGameState* Estado = GetWorld()->GetGameState<AHistoriaGameState>())
	{
		Estado->RegistrarLugar(this);
	}
}

void ALugarDescubrible::AlEntrar(UPrimitiveComponent* Componente, AActor* Otro, UPrimitiveComponent* OtroComponente,
	int32 IndiceCuerpo, bool bBarrido, const FHitResult& Impacto)
{
	if (bDescubierto)
	{
		return;
	}

	const AHistoriaCharacter* Jugador = Cast<AHistoriaCharacter>(Otro);
	if (!Jugador || !Jugador->IsPlayerControlled())
	{
		return;
	}

	bDescubierto = true;
	Rotulo->SetTextRenderColor(FColor(120, 255, 140));

	if (AHistoriaGameState* Estado = GetWorld()->GetGameState<AHistoriaGameState>())
	{
		Estado->MarcarDescubierto(this);
	}
}

void ALugarDescubrible::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// El marcador gira y flota; el rotulo mira siempre a la camara.
	const double Tiempo = GetWorld()->GetTimeSeconds();
	Marcador->AddLocalRotation(FRotator(0.0, 60.0 * DeltaSeconds, 0.0));
	Marcador->SetRelativeLocation(FVector(0.0, 0.0, 350.0 + 30.0 * FMath::Sin(Tiempo * 2.0)));

	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (PC->PlayerCameraManager)
		{
			const FVector HaciaCamara = PC->PlayerCameraManager->GetCameraLocation() - Rotulo->GetComponentLocation();
			Rotulo->SetWorldRotation(FRotator(0.0, HaciaCamara.Rotation().Yaw, 0.0));
		}
	}
}
