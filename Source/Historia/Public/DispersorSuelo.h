#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DispersorSuelo.generated.h"

class UDatosDispersion;
class UInstancedStaticMeshComponent;

/**
 * Pone cesped, flores y piedras alrededor de la camara, cada uno apoyado en el suelo con un rayo vertical
 * (el sistema de hierba del landscape los dejaba flotando en este mapa). Trabaja por trozos: crea los que
 * entran en el radio (uno por fotograma, para no dar tirones) y borra los que se quedan lejos.
 * Que poner en cada sitio lo dice el mapa de capas (hierba, bosque, arena, roca).
 * Lo crea AHistoriaGameMode en L_GranContinente si existe DA_SueloCercano.
 */
UCLASS()
class ADispersorSuelo : public AActor
{
	GENERATED_BODY()

public:
	ADispersorSuelo();

	UPROPERTY(EditAnywhere, Category = "Dispersion")
	TObjectPtr<UDatosDispersion> Datos;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	struct FTrozo
	{
		TArray<TObjectPtr<UInstancedStaticMeshComponent>> Componentes;
	};

	bool CargarCapas();
	/** Pesos (0..1) de hierba, bosque, arena y roca en un punto del mundo. */
	FVector4 PesosEn(double X, double Y) const;
	void ActualizarGrupo(int32 Grupo, const FVector& Camara);
	void CrearTrozo(int32 Grupo, const FIntPoint& Celda);
	void BorrarTrozo(FTrozo& Trozo);

	TArray<uint8> Capas;
	int32 AnchoCapas = 0;
	int32 AltoCapas = 0;
	TMap<FIntPoint, FTrozo> Trozos[2];
	/** Indices de Datos->Variedades de cada grupo. */
	TArray<int32> VariedadesGrupo[2];
};
