#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "ArbolesSubsystem.generated.h"

/**
 * Gestiona los trozos de arboles (AArbolesCelda) en el mundo del EDITOR.
 * El mapa tiene mas de 2 millones de arboles: si el editor los tiene todos dibujados y con choques,
 * al pulsar Play se suman a los del juego y la tarjeta grafica se queda sin memoria.
 * Asi que en el editor:
 *  - solo se dibujan los trozos cercanos a la camara del visor;
 *  - mientras se juega (Play) se ocultan todos los del editor (el juego tiene los suyos).
 * En el juego cada trozo se gestiona solo (ver AArbolesCelda).
 */
UCLASS()
class UArbolesSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickableInEditor() const override { return true; }
};
