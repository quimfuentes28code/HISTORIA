#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DatosDispersion.generated.h"

class UStaticMesh;

/** Una planta o piedra que el dispersor coloca alrededor del jugador. */
USTRUCT(BlueprintType)
struct FVariedadDispersa
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	TObjectPtr<UStaticMesh> Malla;

	/** Grupo 0 = cerca (cesped, flores), grupo 1 = lejos (piedras). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	int32 Grupo = 0;

	/** Ejemplares por metro cuadrado donde el suelo encaja del todo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	float Densidad = 1.0f;

	/** Cuanto le gusta cada capa del suelo (0..1): hierba, suelo de bosque, arena y roca. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	FVector4 Capas = FVector4(1.0, 0.0, 0.0, 0.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	float EscalaMin = 0.8f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	float EscalaMax = 1.2f;

	/** Centimetros que se hunde en el suelo (multiplicado por la escala). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	float Hundir = 0.0f;

	/** Cuanto se inclina segun la pendiente (0 = recto, 1 = pegado al suelo). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	float Inclinar = 0.5f;

	/** Pendiente maxima: componente Z minima de la normal del suelo (0.8 = unos 37 grados). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	float NormalMinima = 0.8f;

	/** Distancia (cm) a la que desaparece. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	float Distancia = 5000.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	bool bSombra = false;
};

/** Configuracion del dispersor de cesped y piedras (DA_SueloCercano, lo rellena Scripts/Python/dispersion_suelo.py). */
UCLASS(BlueprintType)
class UDatosDispersion : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	TArray<FVariedadDispersa> Variedades;

	/** Archivo de capas, relativo a Content (Tools/generador_mapa/datos_suelo.py). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	FString ArchivoCapas = TEXT("DatosJuego/suelo_capas.bin");

	/** Esquina noroeste del mapa y tamano (cm), las mismas que usa el material del terreno. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	FVector2D Esquina = FVector2D(-2500000.0, -1900000.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	FVector2D Tamano = FVector2D(5000002.7, 3800002.1);

	/** Tamano de cada trozo (cm) y radio alrededor de la camara, por grupo (0 cerca, 1 lejos). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	FVector2D TamanoTrozo = FVector2D(2000.0, 6000.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	FVector2D Radio = FVector2D(5000.0, 15000.0);
};
