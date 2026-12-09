#pragma once

#include "CoreMinimal.h"
#include "DatosFauna.h"
#include "GameFramework/Actor.h"
#include "FaunaSalvaje.generated.h"

class AClimaMundo;
class UAnimFauna;
class UCapsuleComponent;
class UMapaNaturaleza;
class USkeletalMeshComponent;
struct FStreamableHandle;

/**
 * Los animales salvajes del Gran Continente.
 *
 * El mapa se divide en cuadros de 300 m. Cada cuadro tiene siempre los mismos grupos (salen de su posicion, no del azar):
 * que especies y cuantos lo dicen DA_Fauna y el bioma. Un grupo solo existe de verdad cerca del jugador; al alejarse se
 * guarda donde estaba y que hacia, y al volver sigue alli.
 * Cada animal pasta, pasea, descansa, duerme, vigila o huye. Los lobos acechan a los herbivoros, pero ni cazan de verdad ni
 * atacan al jugador: el combate no se toca.
 * Cuidado con el rendimiento: numero maximo de animales, piezas que se reutilizan, y los lejanos piensan y se mueven menos
 * veces por segundo.
 * Nunca aparecen a la vista de cerca, ni en ciudades ni caminos (UMapaNaturaleza), ni en el agua si no nadan.
 */
UCLASS()
class AFaunaSalvaje : public AActor
{
	GENERATED_BODY()

public:
	AFaunaSalvaje();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	UPROPERTY(EditAnywhere, Category = "Historia|Fauna")
	TObjectPtr<UDatosFauna> Datos;

	/** Distancias (cm) a las que un grupo aparece y se guarda. */
	UPROPERTY(EditAnywhere, Category = "Historia|Fauna")
	float Aparecer = 30000.f;
	UPROPERTY(EditAnywhere, Category = "Historia|Fauna")
	float Guardar = 38000.f;

private:
	enum class EHacer : uint8 { Quieto, Comer, Andar, Tumbado, Dormido, Vigilar, Huir, Acechar, Levantar, Volar, Posarse };

	struct FAnimal
	{
		int32 Especie = 0;
		USkeletalMeshComponent* Cuerpo = nullptr;
		UAnimFauna* Anim = nullptr;
		UCapsuleComponent* Choque = nullptr;
		FVector Pos = FVector::ZeroVector;
		FVector Destino = FVector::ZeroVector;
		FVector Vel3 = FVector::ZeroVector;      // aves
		FVector Normal = FVector::UpVector;
		double SueloZ = 0.0;
		float Giro = 0.f;
		float GiroQuerido = 0.f;
		float Vel = 0.f;
		float VelQuerida = 0.f;
		float Alabeo = 0.f;
		float Escala = 1.f;
		float Queda = 0.f;           // segundos que quedan de lo que hace
		float Pendiente = 0.f;       // tiempo sin simular (los lejanos van a saltos)
		float MirarSuelo = 0.f;
		float MirarFrente = 0.f;
		float Desvio = 0.f;
		float Atascado = 0.f;
		float Pisada = 0.f;
		float Ritmo = 1.f;
		EHacer Hacer = EHacer::Quieto;
		bool bVisto = false;
	};

	struct FGrupo
	{
		int32 Especie = 0;
		uint32 Semilla = 0;
		int32 Cuantos = 1;
		FVector Centro = FVector::ZeroVector;
		float Miedo = 0.f;           // segundos huyendo que quedan
		float Vigila = 0.f;
		float Hambre = 60.f;         // depredadores: segundos hasta el proximo acecho
		float Cansancio = 0.f;
		float Mudanza = 60.f;        // cuanto falta para cambiar de pasto
		double Desde = 0.0;
		FVector Amenaza = FVector::ZeroVector;
		int32 Presa = INDEX_NONE;
		bool bActivo = false;
		TArray<FAnimal> Animales;
	};

	struct FCargada
	{
		TSharedPtr<FStreamableHandle> Carga;
		bool bLista = false;
		bool bFalta = false;
	};

	bool Lista(int32 Especie);
	void RevisarCuadros(const FVector& Jugador);
	void CrearCuadro(const FIntPoint& Cuadro);
	bool Habitable(const FEspecieAnimal& E, const FVector2D& Donde, FVector& OutSuelo, FVector& OutNormal) const;
	float Actividad(const FEspecieAnimal& E) const;
	bool Activar(FGrupo& G, const FVector& Jugador, bool bYa);
	void Desactivar(FGrupo& G);
	void Pensar(FGrupo& G, int32 Indice, const FVector& Jugador, float VelJugador, float Dt);
	void Elegir(FGrupo& G, FAnimal& A);
	void Hacer(FAnimal& A, EHacer Que, float Segundos);
	void MoverTierra(FGrupo& G, FAnimal& A, float Dt, double Dist);
	void MoverAire(FGrupo& G, FAnimal& A, float Dt);
	void MoverAgua(FGrupo& G, FAnimal& A, const FVector& Jugador, float Dt);
	void Colocar(FAnimal& A, float Dt);
	USkeletalMeshComponent* Pedir(int32 Especie);
	void Devolver(FAnimal& A);

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Cuerpos;
	UPROPERTY(Transient)
	TArray<TObjectPtr<UCapsuleComponent>> Choques;
	TMap<int32, TArray<USkeletalMeshComponent*>> Libres;
	TArray<UCapsuleComponent*> ChoquesLibres;

	TMap<FIntPoint, TArray<FGrupo>> Cuadros;
	TArray<FCargada> Cargadas;
	TWeakObjectPtr<AClimaMundo> Clima;
	TWeakObjectPtr<UMapaNaturaleza> Mapa;
	float Revisar = 0.f;
	float DesdeSalto = 0.f;          // segundos desde que se llego (al llegar, pueden aparecer mas cerca)
	int32 Vivos = 0;
	FVector UltimoJugador = FVector::ZeroVector;
	double TruenoOido = -1000.0;
};
