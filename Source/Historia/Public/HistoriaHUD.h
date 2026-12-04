#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "HistoriaHUD.generated.h"

class UTexture2D;

/** Interfaz dibujada en C++: contador de lugares, brujula, aviso al descubrir uno y mapa del mundo (tecla M). */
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

	/** Radio (en pixeles) de la brujula de la esquina superior derecha. */
	UPROPERTY(EditAnywhere, Category = "Historia|Brujula")
	float RadioBrujula = 70.f;

	/** Imagenes de la brujula (las dibuja Tools/generar_brujula.py y las importa Scripts/Python/importar_brujula.py). */
	UPROPERTY(EditAnywhere, Category = "Historia|Brujula")
	TObjectPtr<UTexture2D> TexturaRosa;

	UPROPERTY(EditAnywhere, Category = "Historia|Brujula")
	TObjectPtr<UTexture2D> TexturaBisel;

	UPROPERTY(EditAnywhere, Category = "Historia|Brujula")
	TObjectPtr<UTexture2D> TexturaCartela;

	/** Letras N, E, S y O (en ese orden). */
	UPROPERTY(EditAnywhere, Category = "Historia|Brujula")
	TArray<TObjectPtr<UTexture2D>> TexturasLetras;

	/** Separacion (en pixeles) entre la brujula y los bordes de la pantalla. */
	UPROPERTY(EditAnywhere, Category = "Historia|Brujula")
	float MargenBrujula = 32.f;

private:
	void DibujarMapa();
	void DibujarBrujula();
};
