#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputActionValue.h"
#include "HistoriaCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UStaticMeshComponent;
class UInputAction;
class UInputMappingContext;

/**
 * Personaje del jugador en tercera persona.
 * - WASD / stick izquierdo: moverse.      Raton / stick derecho: mirar.
 * - Espacio / boton A: saltar. Mantener Espacio en el aire: planear.
 * - Shift / gatillo izquierdo: correr.
 * - V / boton Y: modo vuelo (para recorrer el mapa). Volando: Espacio sube, Ctrl baja, Shift va muy rapido.
 * - M / boton Vista: abrir o cerrar el mapa del mundo.
 * Los controles se crean en C++ (sin assets de Enhanced Input), para que no haya binarios que fusionar.
 * El cuerpo es provisional (formas basicas); se sustituira por un modelo real mas adelante.
 */
UCLASS()
class AHistoriaCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AHistoriaCharacter();

	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void NotifyControllerChanged() override;
	virtual void Landed(const FHitResult& Hit) override;

	UFUNCTION(BlueprintPure, Category = "Historia|Movimiento")
	bool EstaPlaneando() const { return bPlaneando; }

	UFUNCTION(BlueprintPure, Category = "Historia|Movimiento")
	bool EstaVolando() const { return bVolando; }

	UFUNCTION(BlueprintPure, Category = "Historia|Mapa")
	bool MapaAbierto() const { return bMapaAbierto; }

	// --- Componentes ---
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Camara")
	TObjectPtr<USpringArmComponent> BrazoCamara;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Camara")
	TObjectPtr<UCameraComponent> Camara;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Cuerpo")
	TObjectPtr<UStaticMeshComponent> CuerpoProvisional;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Cuerpo")
	TObjectPtr<UStaticMeshComponent> NarizProvisional;

	// --- Ajustes (se pueden cambiar en el editor o en una subclase Blueprint) ---
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Movimiento", meta = (ClampMin = "0"))
	float VelocidadAndar = 500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Movimiento", meta = (ClampMin = "0"))
	float VelocidadCorrer = 900.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Movimiento", meta = (ClampMin = "0"))
	float FuerzaSalto = 700.f;

	/** Velocidad maxima de caida mientras se planea (cm/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Planeo", meta = (ClampMin = "0"))
	float VelocidadCaidaPlaneo = 250.f;

	/** Multiplicador de gravedad mientras se planea (1 = normal). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Planeo", meta = (ClampMin = "0", ClampMax = "1"))
	float GravedadPlaneo = 0.25f;

	/** Control en el aire mientras se planea (0..1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Planeo", meta = (ClampMin = "0", ClampMax = "1"))
	float ControlAirePlaneo = 0.8f;

	/** Velocidad en modo vuelo (cm/s) y con Shift. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Vuelo", meta = (ClampMin = "0"))
	float VelocidadVuelo = 4000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Vuelo", meta = (ClampMin = "0"))
	float VelocidadVueloRapido = 25000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Camara", meta = (ClampMin = "0.05"))
	float SensibilidadMirar = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Camara", meta = (ClampMin = "50"))
	float DistanciaCamara = 400.f;

protected:
	virtual void BeginPlay() override;

private:
	void CrearControles();
	void ActivarControles();

	void Mover(const FInputActionValue& Valor);
	void Mirar(const FInputActionValue& Valor);
	void PulsarSalto();
	void SoltarSalto();
	void EmpezarCorrer();
	void PararCorrer();

	void CambiarVuelo();
	void CambiarMapa();
	void EmpezarBajar() { bBajando = true; }
	void PararBajar() { bBajando = false; }

	void EmpezarPlaneo();
	void PararPlaneo();

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> ContextoControles;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionMover;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionMirar;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionSaltar;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionCorrer;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionVolar;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionMapa;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionBajar;

	bool bVolando = false;
	bool bSubiendo = false;
	bool bBajando = false;
	bool bMapaAbierto = false;
	bool bPlaneando = false;
	bool bCorriendo = false;
	float GravedadNormal = 1.f;
	float ControlAireNormal = 0.35f;
};
