#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"
#include "HistoriaGameState.generated.h"

class ALugarDescubrible;

/** Guarda el progreso de la partida: que lugares existen y cuales se han descubierto. */
UCLASS()
class AHistoriaGameState : public AGameStateBase
{
	GENERATED_BODY()

public:
	void RegistrarLugar(ALugarDescubrible* Lugar);
	void MarcarDescubierto(ALugarDescubrible* Lugar);

	UFUNCTION(BlueprintPure, Category = "Historia|Progreso")
	int32 GetTotalLugares() const { return Lugares.Num(); }

	UFUNCTION(BlueprintPure, Category = "Historia|Progreso")
	int32 GetLugaresDescubiertos() const { return Descubiertos; }

	/** Lugares registrados (para dibujarlos en el mapa). */
	const TArray<TWeakObjectPtr<ALugarDescubrible>>& GetLugares() const { return Lugares; }

	/** Ultimo lugar descubierto y cuando (segundos de juego), para el aviso en pantalla. */
	FText UltimoDescubierto;
	double MomentoUltimoDescubierto = -1000.0;

private:
	UPROPERTY()
	TArray<TWeakObjectPtr<ALugarDescubrible>> Lugares;

	int32 Descubiertos = 0;
};
