#include "RioVivo.h"

#include "Animation/AnimSequenceBase.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"

ARioVivo::ARioVivo()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
}

void ARioVivo::BeginPlay()
{
	Super::BeginPlay();
	if (!Malla || !Nadar || Recorrido.Num() < 3)
	{
		SetActorTickEnabled(false);  // sin el pack de los peces, el rio sigue igual pero vacio
		return;
	}
	Peces.SetNum(Cantidad);
	// Grupitos: uno suelto, dos o tres
	for (int32 I = 0; I < Cantidad;)
	{
		const float R = FMath::FRand();
		const int32 Fin = FMath::Min(Cantidad, I + (R < 0.4f ? 1 : R < 0.75f ? 2 : 3));
		for (const int32 Guia = I; I < Fin; ++I)
		{
			Peces[I].Guia = Guia;
		}
	}
	for (int32 I = 0; I < Cantidad; ++I)
	{
		FPez& Pez = Peces[I];
		USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(this);
		C->SetupAttachment(RootComponent);
		C->SetUsingAbsoluteLocation(true);
		C->SetUsingAbsoluteRotation(true);
		C->SetUsingAbsoluteScale(true);
		C->SetMobility(EComponentMobility::Movable);
		C->SetSkeletalMeshAsset(Malla);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCastShadow(false);
		C->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
		C->bEnableUpdateRateOptimizations = true;
		C->SetCullDistance(Alcance * 1.1f);
		C->SetVisibility(false);
		C->RegisterComponent();
		Pez.Largo = FMath::FRandRange(50.0, 95.0);
		Pez.Crucero = FMath::FRandRange(35.0, 75.0);
		C->SetWorldScale3D(EscalaUnMetro * (Pez.Largo / 100.0));
		C->PlayAnimation(Nadar, true);
		C->SetPosition(FMath::FRandRange(0.f, Nadar->GetPlayLength()), false);
		if (Material)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Material, this);
			// Cada pez, con sus manchas. Tipo: blanco y naranja, los tres colores, naranja entero, dorado o negro
			M->SetScalarParameterValue(TEXT("Semilla"), FMath::FRandRange(0.f, 50.f));
			const float R = FMath::FRand();
			M->SetScalarParameterValue(TEXT("Tipo"), R < 0.38f ? 0.f : R < 0.62f ? 1.f : R < 0.78f ? 2.f : R < 0.90f ? 3.f : 4.f);
			for (int32 K = 0; K < C->GetNumMaterials(); ++K)
			{
				C->SetMaterial(K, M);
			}
		}
		Pez.Cuerpo = C;
		Cuerpos.Add(C);
	}
}

int32 ARioVivo::TramoCercano(const FVector2D& P) const
{
	int32 Mejor = 0;
	double D = TNumericLimits<double>::Max();
	for (int32 I = 0; I < Recorrido.Num(); ++I)
	{
		const double Q = FVector2D::DistSquared(P, FVector2D(Recorrido[I]));
		if (Q < D)
		{
			D = Q;
			Mejor = I;
		}
	}
	return Mejor;
}

int32 ARioVivo::SeguirTramo(const FVector2D& P, int32 Desde) const
{
	int32 Mejor = Desde;
	double D = TNumericLimits<double>::Max();
	for (int32 I = FMath::Max(0, Desde - 4); I <= FMath::Min(Recorrido.Num() - 1, Desde + 4); ++I)
	{
		const double Q = FVector2D::DistSquared(P, FVector2D(Recorrido[I]));
		if (Q < D)
		{
			D = Q;
			Mejor = I;
		}
	}
	return Mejor;
}

bool ARioVivo::TramoTranquilo(int32 I) const
{
	// En los rapidos (mas de un 12 % de cuesta) no hay peces
	const FVector& A = Recorrido[FMath::Max(0, I - 2)];
	const FVector& B = Recorrido[FMath::Min(Recorrido.Num() - 1, I + 2)];
	return FMath::Abs(A.Z - B.Z) < 0.12 * FVector::Dist2D(A, B);
}

bool ARioVivo::AlturaRio(const FVector& Punto, double& OutZ) const
{
	if (Recorrido.Num() < 3)
	{
		return false;
	}
	const FVector2D P(Punto);
	const int32 I = TramoCercano(P);
	if (FVector2D::Distance(P, FVector2D(Recorrido[I])) > MedioAncho)
	{
		return false;
	}
	OutZ = Recorrido[I].Z;
	return true;
}

bool ARioVivo::Colocar(FPez& Pez, const FVector& Centro, int32 TramoCentro, bool bLejos)
{
	// bLejos: solo en el borde del alcance, para que no aparezca delante del jugador
	const double Minimo = bLejos ? Alcance * 0.72 : 0.0;
	for (int32 Intento = 0; Intento < 8; ++Intento)
	{
		FVector P;
		const bool bEst = RadiosEstanque.X > 1.0 && FVector::Dist2D(Centro, Estanque) < Alcance + RadiosEstanque.X && FMath::FRand() < 0.45f;
		int32 I = 0;
		if (bEst)
		{
			const double A = FMath::FRandRange(0.0, UE_DOUBLE_TWO_PI), R = 0.82 * FMath::Sqrt(FMath::FRand());
			P = Estanque + FVector(FMath::Cos(A) * R * RadiosEstanque.X, FMath::Sin(A) * R * RadiosEstanque.Y, 0.0);
		}
		else
		{
			const double Paso = FMath::Max(50.0, FVector::Dist2D(Recorrido[0], Recorrido[1]));
			const int32 N = FMath::CeilToInt32(Alcance / Paso);
			I = TramoCentro + FMath::RandRange(-N, N);
			if (!Recorrido.IsValidIndex(I) || !TramoTranquilo(I))
			{
				continue;
			}
			const FVector Dir = (Recorrido[FMath::Min(I + 1, Recorrido.Num() - 1)] - Recorrido[FMath::Max(I - 1, 0)]).GetSafeNormal2D();
			P = Recorrido[I] + FVector(-Dir.Y, Dir.X, 0.0) * FMath::FRandRange(-1.0, 1.0) * MedioAnchoPeces * 0.8;
		}
		const double D = FVector::Dist2D(P, Centro);
		if (D > Alcance || D < Minimo)
		{
			continue;
		}
		// Los grupitos, separados entre si (en los ultimos intentos, donde se pueda)
		const bool bJuntos = Intento < 6 && Peces.ContainsByPredicate([&P, &Pez](const FPez& Otro)
		{
			return &Otro != &Pez && Otro.bActivo && FVector::Dist2D(Otro.Pos, P) < 900.0;
		});
		if (bJuntos)
		{
			continue;
		}
		Pez.bEnEstanque = bEst;
		Pez.Tramo = I;
		Pez.Hondo = bEst ? FMath::FRandRange(25.0, 130.0) : FMath::FRandRange(22.0, 48.0);
		Pez.Pos = P - FVector(0.0, 0.0, Pez.Hondo);
		Pez.Giro = FMath::FRandRange(-180.0, 180.0);
		Pez.Velocidad = Pez.Crucero;
		Pez.Destino = FVector2D(P);
		Pez.SueloZ = -1.e9;
		Pez.MirarSuelo = 0.f;
		Pez.Pausa = 0.f;
		Pez.Susto = 0.f;
		return true;
	}
	return false;
}

void ARioVivo::ColocarJunto(FPez& Pez, const FPez& Guia)
{
	Pez.bEnEstanque = Guia.bEnEstanque;
	Pez.Tramo = Guia.Tramo;
	Pez.Hondo = Guia.Hondo + FMath::FRandRange(-8.0, 14.0);
	Pez.Giro = Guia.Giro + FMath::FRandRange(-20.0, 20.0);
	const double Rad = FMath::DegreesToRadians(Pez.Giro + (FMath::FRand() < 0.5f ? 115.0 : -115.0));
	Pez.Pos = Guia.Pos + FVector(FMath::Cos(Rad), FMath::Sin(Rad), 0.0) * FMath::FRandRange(70.0, 130.0);
	Pez.Velocidad = Pez.Crucero;
	Pez.Destino = FVector2D(Pez.Pos);
	Pez.SueloZ = -1.e9;
	Pez.MirarSuelo = 0.f;
	Pez.Pausa = 0.f;
	Pez.Susto = 0.f;
}

void ARioVivo::ElegirDestino(FPez& Pez, int32 Indice, const FVector* HuirDe)
{
	const FVector2D P(Pez.Pos);
	// En los grupitos el primero manda y los demas van hacia donde va el
	const FPez& Guia = Peces[Pez.Guia];
	const bool bSeguir = !HuirDe && Pez.Guia != Indice && Guia.bActivo && Guia.bEnEstanque == Pez.bEnEstanque
		&& (FVector2D::Distance(P, FVector2D(Guia.Pos)) > 250.0 || FMath::FRand() < 0.85f);
	if (Pez.bEnEstanque)
	{
		FVector2D D = bSeguir ? Guia.Destino + FVector2D(FMath::FRandRange(-120.0, 120.0), FMath::FRandRange(-120.0, 120.0)) : FVector2D::ZeroVector;
		if (!bSeguir)
		{
			const double A = HuirDe ? FMath::Atan2(P.Y - HuirDe->Y, P.X - HuirDe->X) + FMath::FRandRange(-0.6, 0.6) : FMath::FRandRange(0.0, UE_DOUBLE_TWO_PI);
			const double R = HuirDe ? FMath::FRandRange(500.0, 900.0) : FMath::FRandRange(200.0, 1400.0);
			D = P + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R;
		}
		// Dentro del ovalo
		FVector2D Q((D.X - Estanque.X) / RadiosEstanque.X, (D.Y - Estanque.Y) / RadiosEstanque.Y);
		const double L = Q.Size();
		if (L > 0.82)
		{
			Q *= 0.82 / L;
		}
		Pez.Destino = FVector2D(Estanque.X + Q.X * RadiosEstanque.X, Estanque.Y + Q.Y * RadiosEstanque.Y);
		Pez.Hondo = HuirDe ? FMath::FRandRange(80.0, 150.0) : FMath::FRandRange(22.0, 130.0);
		return;
	}
	// Rio: un punto cercano, rio arriba o rio abajo
	int32 Salto = FMath::RandRange(1, 4) * (FMath::FRand() < 0.5f ? -1 : 1);
	if (bSeguir)
	{
		Salto = FMath::Clamp(SeguirTramo(Guia.Destino, Guia.Tramo) - Pez.Tramo, -4, 4);
		if (FMath::Abs(Salto) < 4)
		{
			// Al lado del que manda, no en la otra orilla
			Pez.Destino = Guia.Destino + FVector2D(FMath::FRandRange(-95.0, 95.0), FMath::FRandRange(-95.0, 95.0));
			Pez.Hondo = Guia.Hondo + FMath::FRandRange(-8.0, 14.0);
			return;
		}
	}
	else if (HuirDe)
	{
		const FVector2D Dir = FVector2D((Recorrido[FMath::Min(Pez.Tramo + 1, Recorrido.Num() - 1)] - Recorrido[FMath::Max(Pez.Tramo - 1, 0)]).GetSafeNormal2D());
		Salto = FVector2D::DotProduct(P - FVector2D(*HuirDe), Dir) > 0.0 ? 4 : -4;
	}
	int32 I = FMath::Clamp(Pez.Tramo + Salto, 0, Recorrido.Num() - 1);
	if (!TramoTranquilo(I))
	{
		I = FMath::Clamp(Pez.Tramo - Salto, 0, Recorrido.Num() - 1);
	}
	const FVector Dir = (Recorrido[FMath::Min(I + 1, Recorrido.Num() - 1)] - Recorrido[FMath::Max(I - 1, 0)]).GetSafeNormal2D();
	Pez.Destino = FVector2D(Recorrido[I] + FVector(-Dir.Y, Dir.X, 0.0) * FMath::FRandRange(-1.0, 1.0) * MedioAnchoPeces * 0.85
		+ Dir * FMath::FRandRange(-120.0, 120.0));
	Pez.Hondo = FMath::FRandRange(20.0, 55.0);
}

void ARioVivo::Mover(FPez& Pez, int32 Indice, const FVector& Jugador, float Dt)
{
	const FVector2D P(Pez.Pos);
	// Se asusta si el jugador se mete cerca
	Pez.Susto = FMath::Max(0.f, Pez.Susto - Dt);
	if (Pez.Susto <= 0.f && FVector::Dist(Jugador, Pez.Pos) < 260.0)
	{
		Pez.Susto = FMath::FRandRange(1.2f, 2.2f);
		Pez.Pausa = 0.f;
		ElegirDestino(Pez, Indice, &Jugador);
	}
	const FVector2D Falta = Pez.Destino - P;
	const double Dist = Falta.Size();
	if (Pez.Pausa > 0.f)
	{
		Pez.Pausa -= Dt;
		if (Pez.Pausa <= 0.f)
		{
			ElegirDestino(Pez, Indice, nullptr);
		}
	}
	else if (Dist < 45.0)
	{
		// Ha llegado: a veces se queda un rato casi quieto
		if (Pez.Susto <= 0.f && FMath::FRand() < 0.4f)
		{
			Pez.Pausa = FMath::FRandRange(1.5f, 6.f);
		}
		else
		{
			ElegirDestino(Pez, Indice, nullptr);
		}
	}

	// Giro suave hacia el destino. Quieto en el rio: de cara a la corriente
	double GiroDeseado = FMath::RadiansToDegrees(FMath::Atan2(Falta.Y, Falta.X));
	double Deseada = Pez.Susto > 0.f ? 260.0 : Pez.Crucero * FMath::Clamp(Dist / 120.0, 0.5, 1.0);
	if (Pez.Guia != Indice && Pez.Susto <= 0.f && FVector2D::Distance(P, FVector2D(Peces[Pez.Guia].Pos)) > 280.0)
	{
		Deseada *= 1.7;  // se ha quedado atras: alcanza a su grupito
	}
	if (Pez.Pausa > 0.f)
	{
		Deseada = 5.0;
		GiroDeseado = Pez.Giro;
		if (!Pez.bEnEstanque)
		{
			const FVector Arriba = Recorrido[FMath::Max(Pez.Tramo - 1, 0)] - Recorrido[FMath::Min(Pez.Tramo + 1, Recorrido.Num() - 1)];
			GiroDeseado = Arriba.Rotation().Yaw;
		}
	}
	const double Error = FMath::FindDeltaAngleDegrees(Pez.Giro, GiroDeseado);
	const double MaxGiro = (Pez.Susto > 0.f ? 320.0 : Pez.Pausa > 0.f ? 35.0 : 85.0) * Dt;
	Pez.Giro = FRotator::NormalizeAxis(Pez.Giro + FMath::Clamp(Error * 2.5 * Dt, -MaxGiro, MaxGiro));
	if (FMath::Abs(Error) > 80.0 && Pez.Susto <= 0.f)
	{
		Deseada *= 0.6;  // en las curvas cerradas frena: si no, daria vueltas alrededor del destino
	}
	Pez.Velocidad = FMath::FInterpTo(Pez.Velocidad, Deseada, Dt, Pez.Susto > 0.f ? 6.0 : 1.6);
	const double Rad = FMath::DegreesToRadians(Pez.Giro);
	FVector2D Nueva = P + FVector2D(FMath::Cos(Rad), FMath::Sin(Rad)) * Pez.Velocidad * Dt;

	// Sin salirse del agua
	double Superficie = Estanque.Z;
	if (Pez.bEnEstanque)
	{
		FVector2D Q((Nueva.X - Estanque.X) / RadiosEstanque.X, (Nueva.Y - Estanque.Y) / RadiosEstanque.Y);
		const double L = Q.Size();
		if (L > 0.88)
		{
			Q *= 0.88 / L;
			Nueva = FVector2D(Estanque.X + Q.X * RadiosEstanque.X, Estanque.Y + Q.Y * RadiosEstanque.Y);
		}
	}
	else
	{
		Pez.Tramo = SeguirTramo(Nueva, Pez.Tramo);
		const int32 Sig = FMath::Min(Pez.Tramo + 1, Recorrido.Num() - 1), Ant = FMath::Max(Pez.Tramo - 1, 0);
		const FVector2D A(Recorrido[Ant]), B(Recorrido[Sig]);
		const FVector2D AB = B - A;
		const double T = FMath::Clamp(FVector2D::DotProduct(Nueva - A, AB) / FMath::Max(AB.SizeSquared(), 1.0), 0.0, 1.0);
		const FVector2D Eje = A + AB * T;
		const FVector2D Lado = Nueva - Eje;
		const double L = Lado.Size();
		if (L > MedioAnchoPeces)
		{
			Nueva = Eje + Lado * (FMath::FInterpTo(L, static_cast<double>(MedioAnchoPeces), Dt, 3.0) / L);
		}
		Superficie = FMath::Lerp(Recorrido[Ant].Z, Recorrido[Sig].Z, T);
	}

	// El fondo (y las piedras), de vez en cuando
	Pez.MirarSuelo -= Dt;
	if (Pez.MirarSuelo <= 0.f)
	{
		Pez.MirarSuelo = FMath::FRandRange(0.25f, 0.45f);
		const FVector2D Delante = Nueva + FVector2D(FMath::Cos(Rad), FMath::Sin(Rad)) * (Pez.Largo * 0.5);
		FHitResult Golpe;
		Pez.SueloZ = GetWorld()->LineTraceSingleByChannel(Golpe, FVector(Delante, Superficie), FVector(Delante, Superficie - 600.0), ECC_WorldStatic,
			FCollisionQueryParams(SCENE_QUERY_STAT(HistoriaPeces), false, this)) ? Golpe.ImpactPoint.Z : -1.e9;
	}
	const double Grueso = Pez.Largo * 0.16;
	double ZDeseada = FMath::Max(Superficie - Pez.Hondo, Pez.SueloZ + Grueso + 3.0);
	if (ZDeseada > Superficie - Grueso * 0.9)
	{
		ZDeseada = Superficie - Grueso * 0.9;
		if (Pez.Pausa <= 0.f && Pez.Susto <= 0.f)
		{
			// Aqui casi no cubre: da la vuelta hacia el centro
			Pez.Destino = Pez.bEnEstanque ? FVector2D(Estanque) : FVector2D(Recorrido[Pez.Tramo]);
		}
	}
	const double ZAntes = Pez.Pos.Z;
	const double Z = FMath::FInterpTo(ZAntes, ZDeseada, Dt, 1.8);
	Pez.Pos = FVector(Nueva, Z);

	const double Cabeceo = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2((Z - ZAntes) / FMath::Max(Dt, 0.001f), FMath::Max(Pez.Velocidad, 25.0))), -25.0, 25.0);
	const FQuat Rumbo = FRotator(Cabeceo, Pez.Giro, FMath::Clamp(Error * 0.15, -12.0, 12.0)).Quaternion();
	const FQuat Giro = Rumbo * FRotator(0.0, GiroMalla, 0.0).Quaternion();
	const FVector Escala = EscalaUnMetro * (Pez.Largo / 100.0);
	Pez.Cuerpo->SetWorldLocationAndRotation(Pez.Pos - Giro.RotateVector(CentroMalla * Escala), Giro);
	// La cola se mueve al ritmo de la velocidad (los peces pequenos, mas deprisa)
	Pez.Cuerpo->SetPlayRate(static_cast<float>(FMath::Clamp(0.45 + Pez.Velocidad / Pez.Largo * 0.75, 0.45, 3.2)));
}

void ARioVivo::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* Pc = GetWorld()->GetFirstPlayerController();
	const APawn* Jugador = Pc ? Pc->GetPawn() : nullptr;
	if (!Jugador)
	{
		return;
	}
	const FVector Centro = Jugador->GetActorLocation();
	EsperaReparto -= DeltaSeconds;
	if (EsperaReparto <= 0.f)
	{
		const int32 Tramo = TramoCercano(FVector2D(Centro));
		const double Lejos = FMath::Min(FVector::Dist2D(Centro, Recorrido[Tramo]),
			FMath::Max(0.0, FVector::Dist2D(Centro, Estanque) - RadiosEstanque.X));
		const bool bCerca = Lejos < Alcance && FMath::Abs(Centro.Z - Recorrido[Tramo].Z) < Alcance * 2.0;
		int32 Activos = 0;
		for (const FPez& Pez : Peces)
		{
			Activos += Pez.bActivo ? 1 : 0;
		}
		// Al llegar (o tras un viaje rapido) aparecen todos de golpe, aun lejos; despues, solo en el borde
		const bool bPrimera = Activos == 0;
		// Cada grupito aparece y desaparece junto: cuentan el sitio y la distancia del que manda
		for (int32 I = 0; I < Peces.Num(); ++I)
		{
			FPez& Pez = Peces[I];
			if (Pez.Guia != I)
			{
				continue;
			}
			bool bEsta = Pez.bActivo && bCerca && FVector::Dist2D(Pez.Pos, Centro) <= Alcance * 1.1;
			const bool bNuevo = !bEsta && bCerca && Colocar(Pez, Centro, Tramo, !bPrimera);
			bEsta |= bNuevo;
			for (int32 J = I; J < Peces.Num() && Peces[J].Guia == I; ++J)
			{
				if (bNuevo && J != I)
				{
					ColocarJunto(Peces[J], Pez);
				}
				if (Peces[J].bActivo != bEsta)
				{
					Peces[J].bActivo = bEsta;
					Peces[J].Cuerpo->SetVisibility(bEsta);
				}
			}
		}
		EsperaReparto = bCerca ? 0.5f : 2.f;
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);
	for (int32 I = 0; I < Peces.Num(); ++I)
	{
		if (Peces[I].bActivo)
		{
			Mover(Peces[I], I, Centro, Dt);
		}
	}
}
