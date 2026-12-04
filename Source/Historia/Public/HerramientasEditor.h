#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HerramientasEditor.generated.h"

class UMaterialInterface;
class ALandscape;

/**
 * Funciones para los scripts de Python del editor (unreal.HerramientasEditor.*).
 * Solo funcionan en el editor; en el juego empaquetado devuelven nullptr / false.
 */
UCLASS()
class UHerramientasEditor : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Crea un landscape nuevo en el nivel abierto a partir de un PNG de alturas de 16 bits en gris.
	 * Esquina = posicion de la esquina noroeste (no el centro). El tamano del PNG debe ser
	 * ComponentesX * SeccionesPorComponente * QuadsPorSeccion + 1 (igual en Y).
	 * Con World Partition reparte el landscape en trozos de TamanoRejilla x TamanoRejilla componentes.
	 */
	UFUNCTION(BlueprintCallable, Category = "Historia|Editor")
	static ALandscape* CrearLandscapeDesdePng(const FString& RutaPng, FVector Esquina, FVector Escala,
		int32 SeccionesPorComponente, int32 QuadsPorSeccion, UMaterialInterface* Material, int32 TamanoRejilla);

	/**
	 * Copia al landscape las alturas de un rectangulo de un PNG de 16 bits en gris del mismo tamano que el
	 * landscape (X0..X1, Y0..Y1 en vertices, incluidos). Solo cambian los trozos del landscape de esa zona.
	 * Sirve para retocar una zona (por ejemplo, excavar un rio) sin rehacer todo el landscape.
	 */
	UFUNCTION(BlueprintCallable, Category = "Historia|Editor")
	static bool CopiarAlturasDesdePng(ALandscape* Landscape, const FString& RutaPng, int32 X0, int32 Y0, int32 X1, int32 Y1);
};
