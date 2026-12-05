#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ArbolesCelda.generated.h"

class UStaticMesh;
class UHierarchicalInstancedStaticMeshComponent;
class UInstancedSkinnedMeshComponent;
class USkinnedAsset;

/**
 * Un trozo del mapa (por ejemplo 2 x 2 km) con todos sus arboles y plantas como instancias.
 * Una sola pieza dibuja miles de copias de cada malla: mucho mas ligero que un actor por arbol.
 * Lo rellena el script Scripts/Python/colocar_arboles_mapa.py.
 *
 * En el juego cada trozo se gestiona solo (optimizacion):
 *  - solo se dibuja si la camara esta cerca (los arboles desaparecen igualmente a ~900 m);
 *  - solo tiene choques (colision) si el jugador esta muy cerca: crear millones de choques al cargar
 *    dejaba el juego a 1 fps;
 *  - el viento solo mueve los arboles cercanos (lo demas no se nota y gasta mucho en sombras).
 * En el editor tambien (lo hace UArbolesSubsystem): solo se dibujan los trozos cercanos a la camara
 * del visor, nunca tienen choques y se ocultan todos mientras se juega con Play.
 */
UCLASS()
class AArbolesCelda : public AActor
{
	GENERATED_BODY()

public:
	AArbolesCelda();

	/** Anade copias de una malla. Distancias de desaparicion en cm (0 = sin limite). */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	void AnadirInstancias(UStaticMesh* Malla, const TArray<FTransform>& Transformaciones, float DistanciaInicioDesvanecer,
		float DistanciaFin, bool bColision);

	/**
	 * Anade copias de un arbol con esqueleto (los "Megaplant" de Fab: sus hojas son piezas de un ensamblado
	 * Nanite que solo se dibujan asi; necesitan r.Nanite.Foliage=1 en Config/DefaultEngine.ini).
	 * Choque del tronco (invisible): MallaChoque si se da (una malla con las formas del tronco y las raices,
	 * Scripts/Python/choques_arboles.py); si no y RadioChoque > 0, un cilindro.
	 */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	void AnadirInstanciasEsqueleto(USkinnedAsset* Malla, const TArray<FTransform>& Transformaciones,
		float DistanciaInicioDesvanecer, float DistanciaFin, float RadioChoque, float AltoChoque, UStaticMesh* MallaChoque);

	/** Borra todas las instancias de este trozo. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	void Vaciar();

	/** Numero total de instancias. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	int32 TotalInstancias() const;

	/** Margen (cm) sobre la distancia de desaparicion de los arboles para empezar a dibujar el trozo. */
	UPROPERTY(EditAnywhere, Category = "Arboles|Optimizacion")
	float MargenDibujo = 15000.f;

	/** Distancia (cm) del jugador al trozo para activar sus choques. */
	UPROPERTY(EditAnywhere, Category = "Arboles|Optimizacion")
	float DistanciaColision = 25000.f;

	/** Distancia (cm) hasta la que el viento mueve los arboles. */
	UPROPERTY(EditAnywhere, Category = "Arboles|Optimizacion")
	int32 DistanciaViento = 5000;

	virtual void PostLoad() override;
	virtual void PostDuplicate(bool bDuplicateForPIE) override;

	/** Solo en el mundo del editor: dibuja el trozo si el punto (camara del visor) esta cerca. Sin punto: oculto. */
	void ActualizarEditor(bool bHayPunto, const FVector& Punto);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Motivo) override;

	UPROPERTY(VisibleAnywhere, Category = "Arboles")
	TObjectPtr<USceneComponent> Raiz;

	UPROPERTY(VisibleAnywhere, Category = "Arboles")
	TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Grupos;

	/** Arboles con esqueleto (Megaplant), uno por malla */
	UPROPERTY(VisibleAnywhere, Category = "Arboles")
	TArray<TObjectPtr<UInstancedSkinnedMeshComponent>> GruposEsqueleto;

	/** Que grupos deben tener choques en el juego (se guarda; las piezas pueden guardarse sin choques). */
	UPROPERTY()
	TArray<bool> ColisionDeseada;

private:
	/** Prepara el trozo para el juego antes de que se registren sus piezas: oculto y sin choques. */
	void PrepararParaJuego();
	/** Igual para el mundo del editor: oculto y sin choques hasta que la camara del visor se acerque. */
	void PrepararParaEditor();
	/** Apunta en ColisionDeseada los choques actuales de cada grupo si aun no estaban apuntados. */
	void ApuntarColision();
	void CalcularDistanciaDibujo();
	void CalcularCaja();
	void PonerVisible(bool bVisible);
	void Actualizar();

	FBox Caja = FBox(ForceInit);
	float DistanciaDibujo = 100000.f;
	bool bDibujado = true;
	bool bConColision = true;
	bool bPreparado = false;
	bool bPreparadoEditor = false;
	FTimerHandle Temporizador;
};
