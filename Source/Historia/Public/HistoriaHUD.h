#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "HistoriaHUD.generated.h"

/** Interfaz minima dibujada en C++: contador de lugares y aviso al descubrir uno. */
UCLASS()
class AHistoriaHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

	/** Segundos que se muestra el aviso "Has descubierto...". */
	UPROPERTY(EditAnywhere, Category = "Historia|HUD")
	float DuracionAviso = 4.f;
};
