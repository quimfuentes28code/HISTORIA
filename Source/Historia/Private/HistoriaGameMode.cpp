#include "HistoriaGameMode.h"

#include "AmbienteNatural.h"
#include "ClimaMundo.h"
#include "DatosDispersion.h"
#include "DatosFauna.h"
#include "DispersorSuelo.h"
#include "Engine/World.h"
#include "FaunaSalvaje.h"
#include "HistoriaCharacter.h"
#include "HistoriaGameState.h"
#include "HistoriaHUD.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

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
	CrearNaturaleza(Mundo);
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

void AHistoriaGameMode::CrearNaturaleza(UWorld* Mundo)
{
	// Para comparar con y sin: -SinNaturaleza, -SinFauna, -SinClima, -SinPlantas
	const TCHAR* Orden = FCommandLine::Get();
	if (FParse::Param(Orden, TEXT("SinNaturaleza")))
	{
		return;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Mundo->SpawnActor<AAmbienteNatural>(Params);
	if (!FParse::Param(Orden, TEXT("SinClima")))
	{
		Mundo->SpawnActor<AClimaMundo>(Params);
	}
	Params.bDeferConstruction = true;
	UDatosDispersion* Plantas = LoadObject<UDatosDispersion>(nullptr, TEXT("/Game/Naturaleza/Datos/DA_Naturaleza.DA_Naturaleza"));
	if (Plantas && !FParse::Param(Orden, TEXT("SinPlantas")))
	{
		if (ADispersorSuelo* D = Mundo->SpawnActor<ADispersorSuelo>(FVector::ZeroVector, FRotator::ZeroRotator, Params))
		{
			D->Datos = Plantas;
			D->PresupuestoMs = 1.5f;
			D->FinishSpawning(FTransform::Identity);
		}
	}
	UDatosFauna* Animales = LoadObject<UDatosFauna>(nullptr, TEXT("/Game/Naturaleza/Datos/DA_Fauna.DA_Fauna"));
	if (Animales && !FParse::Param(Orden, TEXT("SinFauna")))
	{
		if (AFaunaSalvaje* F = Mundo->SpawnActor<AFaunaSalvaje>(FVector::ZeroVector, FRotator::ZeroRotator, Params))
		{
			F->Datos = Animales;
			F->FinishSpawning(FTransform::Identity);
		}
	}
}
