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

	/**
	 * Arboles lejanos: una version muy simple (cono o copa redonda con su color) de cada arbol del trozo, que se
	 * ve de DistanciaInicio a DistanciaFin. Asi el bosque sigue viendose hasta el horizonte sin gastar casi nada.
	 * Tabla: trozo de la ruta del modelo del arbol (p. ej. "Tree_Norway_Spruce") -> malla simple (tamano 1 m,
	 * base en Z = 0). Cada copia toma el tamano y la posicion de la copa del arbol real. UnoDeCada: 1 = todos.
	 * Borra antes los lejanos que hubiera. Devuelve cuantos crea.
	 */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	int32 CrearLejanos(const TMap<FString, UStaticMesh*>& Tabla, float DistanciaInicio, float DistanciaFin, int32 UnoDeCada);

	/** Borra los arboles lejanos de este trozo. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	void BorrarLejanos();

	/** Cambia hasta donde se ven los arboles de verdad (no los lejanos ni los choques). Solo toca los grupos que
	 * ahora desaparecen mas alla de SoloSiFinMayorQue (asi no cambia plantas pequenas). Devuelve cuantos grupos. */
	/** Vuelve a plantar cada arbol y roca en el suelo real (rayos contra el Landscape): si flota, baja hasta el punto
	 * mas bajo del suelo alrededor de su base (asi en cuesta el lado de abajo no queda en el aire) y se hunde
	 * Hundir cm (por escala). Si esta demasiado enterrado (por ejemplo tras subir el terreno), sube. Devuelve
	 * cuantos se han movido. Llamar despues de cualquier cambio del terreno, con el mapa entero cargado. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	int32 PegarAlSuelo(float Hundir = 15.f, float EnterradoMax = 600.f);

	/** Quita los arboles y rocas (y sus choques) de una zona cuya base quede por debajo de ZMax: por ejemplo los que
	 * quedan bajo el mar al abrir un canal. Llamar despues de PegarAlSuelo. Devuelve cuantas copias quita. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	int32 QuitarBajoAltura(FVector2D Min, FVector2D Max, float ZMax);

	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	int32 CambiarDistanciaArboles(float DistanciaInicioDesvanecer, float DistanciaFin, float SoloSiFinMayorQue);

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
	void PonerVisibleLejos(bool bVisible);
	void Actualizar();
	/** Vuelve a apagar el tick de los arboles con esqueleto (ver PonerVisible). */
	void ApagarTickEsqueleto();

	FBox Caja = FBox(ForceInit);
	float DistanciaDibujo = 100000.f;
	/** Distancia hasta la que se dibujan los arboles lejanos (0 = el trozo no tiene) */
	float DistanciaLejos = 0.f;
	bool bDibujado = true;
	bool bDibujadoLejos = true;
	bool bConColision = true;
	bool bPreparado = false;
	bool bPreparadoEditor = false;
	FTimerHandle Temporizador;
	FTimerHandle TemporizadorEsqueleto;
};
