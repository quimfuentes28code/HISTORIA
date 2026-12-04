#include "HistoriaGameMode.h"

#include "DatosDispersion.h"
#include "DispersorSuelo.h"
#include "Engine/World.h"
#include "HistoriaCharacter.h"
#include "HistoriaGameState.h"
#include "HistoriaHUD.h"

AHistoriaGameMode::AHistoriaGameMode()
{
	DefaultPawnClass = AHistoriaCharacter::StaticClass();
	GameStateClass = AHistoriaGameState::StaticClass();
	HUDClass = AHistoriaHUD::StaticClass();
}

void AHistoriaGameMode::StartPlay()
{
	Super::StartPlay();
	UWorld* Mundo = GetWorld();
	if (!Mundo || !Mundo->GetMapName().Contains(TEXT("L_GranContinente")))
	{
		return;
	}
	UDatosDispersion* Datos = LoadObject<UDatosDispersion>(nullptr, TEXT("/Game/GranContinente/Datos/DA_SueloCercano.DA_SueloCercano"));
	if (!Datos)
	{
		UE_LOG(LogTemp, Warning, TEXT("Sin DA_SueloCercano: ejecuta Scripts/Python/dispersion_suelo.py"));
		return;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.bDeferConstruction = true;
	ADispersorSuelo* Dispersor = Mundo->SpawnActor<ADispersorSuelo>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
	if (Dispersor)
	{
		Dispersor->Datos = Datos;
		Dispersor->FinishSpawning(FTransform::Identity);
	}
}
