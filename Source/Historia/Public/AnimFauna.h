#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "AnimFauna.generated.h"

class UAnimSequenceBase;

/**
 * Animacion minima de un animal: una secuencia cada vez, fundida con la anterior al cambiar. Sin Animation Blueprint:
 * vale para cualquier esqueleto y cuesta muy poco.
 */
UCLASS(Transient)
class UAnimFauna : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Pasa a otra secuencia. Si ya es la actual, solo cambia el ritmo. */
	void Poner(UAnimSequenceBase* Nueva, float NuevoRitmo, bool bNuevoBucle = true, float Mezcla = 0.3f, float Inicio = 0.f);

	UAnimSequenceBase* GetActual() const { return Actual; }
	/** Segundos que quedan (muy grande si se repite) */
	float Queda() const;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequenceBase> Actual;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequenceBase> Anterior;

	float T = 0.f;
	float TAnterior = 0.f;
	float Ritmo = 1.f;
	float RitmoAnterior = 1.f;
	float Peso = 1.f;
	float VelocidadMezcla = 3.f;
	bool bBucle = true;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void NativeUpdateAnimation(float Dt) override;
};
