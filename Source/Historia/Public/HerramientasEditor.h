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
};
