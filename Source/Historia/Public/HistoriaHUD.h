#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "HistoriaHUD.generated.h"

class UTexture2D;

/** Interfaz dibujada en C++: contador de lugares, aviso al descubrir uno y mapa del mundo (tecla M). */
UCLASS()
class AHistoriaHUD : public AHUD
{
	GENERATED_BODY()

public:
	AHistoriaHUD();
	virtual void DrawHUD() override;

	/** Imagen del mapa: cubre todo el terreno del Gran Continente, de la esquina noroeste a la sureste. */
	UPROPERTY(EditAnywhere, Category = "Historia|Mapa")
	TObjectPtr<UTexture2D> TexturaMapa;

	/** Esquina del terreno (cm) y tamano (cm) que cubre la imagen del mapa (ver datos_unreal.json). */
	UPROPERTY(EditAnywhere, Category = "Historia|Mapa")
	FVector2D EsquinaMapa = FVector2D(-2500000.0, -1900000.0);

	UPROPERTY(EditAnywhere, Category = "Historia|Mapa")
	FVector2D TamanoMapa = FVector2D(5000002.7, 3800002.1);

	/** Segundos que se muestra el aviso "Has descubierto...". */
	UPROPERTY(EditAnywhere, Category = "Historia|HUD")
	float DuracionAviso = 4.f;

private:
	void DibujarMapa();
};
