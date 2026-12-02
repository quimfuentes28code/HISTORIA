#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "HistoriaGameMode.generated.h"

/** Reglas de la partida: que personaje, HUD y estado de juego se usan. */
UCLASS()
class AHistoriaGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AHistoriaGameMode();
};
