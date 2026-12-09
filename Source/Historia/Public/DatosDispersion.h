#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DatosDispersion.generated.h"

class UMaterialInterface;
class UStaticMesh;

/** Una planta o piedra que el dispersor coloca alrededor del jugador. */
USTRUCT(BlueprintType)
struct FVariedadDispersa
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	TObjectPtr<UStaticMesh> Malla;

	/** Material propio en vez del de la malla (asi no se tocan los packs de Fab) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	TObjectPtr<UMaterialInterface> Material;

	/** Grupo 0 = cerca (cesped, flores), grupo 1 = lejos (piedras). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	int32 Grupo = 0;

	/** Ejemplares por metro cuadrado donde el suelo encaja del todo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	float Densidad = 1.0f;

	/** Cuanto le gusta cada capa del suelo (0..1): hierba, suelo de bosque, arena y roca. Primera negativa = da igual. */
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

	// --- Naturaleza viva (solo si bNatural): pregunta al mapa de biomas (UMapaNaturaleza) ---

	/** Respeta ciudades y caminos y usa los campos de abajo. Las variedades antiguas lo tienen apagado y no cambian. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Naturaleza")
	bool bNatural = false;

	/** Cuanto le gusta cada bioma (19 valores, orden de EBioma sin "Nada"). Vacio = todos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Naturaleza")
	TArray<float> Biomas;

	/** Crece en corros: tamano del corro (cm, 0 = suelto por todas partes) y que parte del suelo ocupan (0..1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Naturaleza")
	float Corro = 0.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Naturaleza")
	float Ocupa = 0.4f;

	/** Cercania al agua que necesita (0 = da igual, 1 = en la misma orilla) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Naturaleza")
	float Agua = 0.0f;

	/** Altura del suelo sobre el mar (cm) entre la que crece. Minima negativa = dentro del agua. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Naturaleza")
	FVector2D Altura = FVector2D(60.0, 1000000.0);

	/** Centimetros sobre el suelo (insectos) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Naturaleza")
	FVector2D Elevar = FVector2D::ZeroVector;

	/** Solido de cerca (troncos, rocas) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Naturaleza")
	bool bSolido = false;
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

	/** El grupo 1 son piedras: solidas de cerca, y las pequenas se pueden empujar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dispersion")
	bool bPiedras = true;
};
