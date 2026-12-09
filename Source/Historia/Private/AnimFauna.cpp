#include "AnimFauna.h"

#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequenceBase.h"
#include "AnimationRuntime.h"

namespace
{
	/** La parte que calcula la postura (en otro hilo): por eso copia los datos antes. */
	struct FProxyFauna : public FAnimInstanceProxy
	{
		FProxyFauna() = default;
		explicit FProxyFauna(UAnimInstance* Dueno) : FAnimInstanceProxy(Dueno) {}

		const UAnimSequenceBase* A = nullptr;
		const UAnimSequenceBase* B = nullptr;
		float Ta = 0.f;
		float Tb = 0.f;
		float Peso = 1.f;
		bool bBucle = true;

		virtual void PreUpdate(UAnimInstance* Anim, float Dt) override
		{
			FAnimInstanceProxy::PreUpdate(Anim, Dt);
			const UAnimFauna* F = CastChecked<UAnimFauna>(Anim);
			A = F->Actual;
			B = F->Anterior;
			Ta = F->T;
			Tb = F->TAnterior;
			Peso = F->Peso;
			bBucle = F->bBucle;
		}

		virtual bool Evaluate(FPoseContext& Salida) override
		{
			if (!A)
			{
				Salida.ResetToRefPose();
				return true;
			}
			if (B && Peso < 1.f)
			{
				FPoseContext Una(Salida), Otra(Salida);
				Una.ResetToRefPose();
				Otra.ResetToRefPose();
				FAnimationPoseData Da(Una), Db(Otra), Ds(Salida);
				A->GetAnimationPose(Da, FAnimExtractContext(double(Ta), false, {}, bBucle));
				B->GetAnimationPose(Db, FAnimExtractContext(double(Tb), false, {}, true));
				FAnimationRuntime::BlendTwoPosesTogether(Da, Db, FMath::SmoothStep(0.f, 1.f, Peso), Ds);
			}
			else
			{
				FAnimationPoseData Ds(Salida);
				A->GetAnimationPose(Ds, FAnimExtractContext(double(Ta), false, {}, bBucle));
			}
			return true;
		}
	};
}

FAnimInstanceProxy* UAnimFauna::CreateAnimInstanceProxy()
{
	return new FProxyFauna(this);
}

void UAnimFauna::Poner(UAnimSequenceBase* Nueva, float NuevoRitmo, bool bNuevoBucle, float Mezcla, float Inicio)
{
	if (!Nueva)
	{
		return;
	}
	if (Nueva == Actual && bBucle && bNuevoBucle)
	{
		Ritmo = NuevoRitmo;
		return;
	}
	if (Actual && Mezcla > 0.f)
	{
		Anterior = Actual;
		TAnterior = T;
		RitmoAnterior = Ritmo;
		Peso = 0.f;
		VelocidadMezcla = 1.f / Mezcla;
	}
	else
	{
		Peso = 1.f;
	}
	Actual = Nueva;
	T = FMath::Clamp(Inicio, 0.f, Nueva->GetPlayLength());
	Ritmo = NuevoRitmo;
	bBucle = bNuevoBucle;
}

float UAnimFauna::Queda() const
{
	return !Actual || bBucle ? BIG_NUMBER : (Actual->GetPlayLength() - T) / FMath::Max(0.01f, Ritmo);
}

void UAnimFauna::NativeUpdateAnimation(float Dt)
{
	Super::NativeUpdateAnimation(Dt);
	if (Actual)
	{
		const float L = FMath::Max(0.01f, Actual->GetPlayLength());
		T += Dt * Ritmo;
		T = bBucle ? FMath::Fmod(T, L) : FMath::Min(T, L);
	}
	if (Peso < 1.f)
	{
		Peso = FMath::Min(1.f, Peso + Dt * VelocidadMezcla);
		if (Anterior)
		{
			TAnterior = FMath::Fmod(TAnterior + Dt * RitmoAnterior, FMath::Max(0.01f, Anterior->GetPlayLength()));
		}
		if (Peso >= 1.f)
		{
			Anterior = nullptr;
		}
	}
}
