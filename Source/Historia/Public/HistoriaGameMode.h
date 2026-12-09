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

	/** En L_GranContinente crea el dispersor de cesped y piedras (si existe DA_SueloCercano). */
	virtual void StartPlay() override;

private:
	/** Plantas por bioma, animales, tiempo y sonidos de la naturaleza (World Alive). */
	void CrearNaturaleza(UWorld* Mundo);
};
