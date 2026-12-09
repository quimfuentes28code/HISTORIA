#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DatosFauna.generated.h"

class UAnimSequenceBase;
class UMaterialInterface;
class USkeletalMesh;

UENUM(BlueprintType)
enum class ETipoAnimal : uint8
{
	Herbivoro,    // pasta en manada y huye
	Depredador,   // patrulla, acecha herbivoros y se aparta del jugador
	Gigante,      // elefantes y rinocerontes: no huyen, se apartan despacio
	Reptil,       // quieto en la orilla
	Ave,          // bandada en el suelo que levanta el vuelo
	Rapaz,        // planea en circulos
	Pez
};

UENUM(BlueprintType)
enum class EHabito : uint8
{
	Diurno, Crepuscular, Nocturno, Siempre
};

/** Una especie. Las rutas son "blandas": si en un PC falta el pack de Fab, esa especie no sale y ya esta. */
USTRUCT(BlueprintType)
struct FEspecieAnimal
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	FName Nombre;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	ETipoAnimal Tipo = ETipoAnimal::Herbivoro;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	EHabito Habito = EHabito::Diurno;

	/** Especie del primero del grupo (el ciervo macho de un grupo de ciervas) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	FName Jefe;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<USkeletalMesh> Malla;

	/** Material propio (opcional) para todas las partes */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UMaterialInterface> Material;

	/** Posturas de estar quieto, de comer, y las demas */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TArray<TSoftObjectPtr<UAnimSequenceBase>> Quieto;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TArray<TSoftObjectPtr<UAnimSequenceBase>> Comer;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Andar;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Correr;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Tumbarse;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Tumbado;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Dormido;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Levantarse;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Llamada;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Volar;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TSoftObjectPtr<UAnimSequenceBase> Planear;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float Escala = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float Variacion = 0.1f;

	/** Giro del modelo para que mire hacia +X */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float GiroMalla = -90.f;

	/** Velocidad a la que van y la propia de la animacion a escala 1 (cm/s): asi no patinan las patas */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float VelAndar = 120.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float VelCorrer = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float AnimAndar = 120.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float AnimCorrer = 900.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	int32 GrupoMin = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	int32 GrupoMax = 1;

	/** Distancias (cm) a las que mira al jugador y a las que se va */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float Alerta = 4500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float Huida = 2200.f;

	/** Media anchura del cuerpo (cm) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float Cuerpo = 45.f;

	/** Grupos por km2 en cada bioma (19 valores, orden de EBioma sin "Nada") */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TArray<float> Biomas;

	/** Solo cerca del agua (0 = da igual, 1 = en la orilla) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	float Orilla = 0.f;

	/** Sonido suelto (P_<Sonido>_n) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	FString Sonido;
};

/** Todas las especies (DA_Fauna, lo rellena Scripts/Python/naturaleza_fauna.py). */
UCLASS(BlueprintType)
class UDatosFauna : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fauna")
	TArray<FEspecieAnimal> Especies;
};
