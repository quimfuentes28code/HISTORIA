#include "MapaNaturaleza.h"

#include "Engine/World.h"
#include "LandscapeProxy.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
	constexpr int32 Canales = 5;
	// Esquina noroeste y tamano del mapa (cm), como en UDatosDispersion y en el material del terreno
	const FVector2D Esquina(-2500000.0, -1900000.0);
	const FVector2D Tamano(5000002.7, 3800002.1);
}

void UMapaNaturaleza::Initialize(FSubsystemCollectionBase& Coleccion)
{
	Super::Initialize(Coleccion);
	const UWorld* Mundo = GetWorld();
	if (!Mundo || !Mundo->IsGameWorld() || !Mundo->GetMapName().Contains(TEXT("L_GranContinente")))
	{
		return;
	}
	TArray<uint8> Bytes;
	const FString Ruta = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("DatosJuego/naturaleza.bin"));
	if (!FFileHelper::LoadFileToArray(Bytes, *Ruta) || Bytes.Num() < 16 || FMemory::Memcmp(Bytes.GetData(), "HNA1", 4) != 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("MapaNaturaleza: no puedo leer %s (python Tools/mapa_naturaleza.py)"), *Ruta);
		return;
	}
	int32 Cabecera[3];
	FMemory::Memcpy(Cabecera, Bytes.GetData() + 4, 12);
	if (Cabecera[0] <= 0 || Cabecera[1] <= 0 || Cabecera[2] != Canales || int64(Bytes.Num()) < 16 + int64(Cabecera[0]) * Cabecera[1] * Canales)
	{
		return;
	}
	Ancho = Cabecera[0];
	Alto = Cabecera[1];
	Bytes.RemoveAt(0, 16);
	Datos = MoveTemp(Bytes);
}

FMuestraNaturaleza UMapaNaturaleza::Muestra(double X, double Y) const
{
	FMuestraNaturaleza M;
	const double U = (X - Esquina.X) / Tamano.X * Ancho;
	const double V = (Y - Esquina.Y) / Tamano.Y * Alto;
	if (Ancho <= 0 || U < 0.0 || V < 0.0 || U >= Ancho || V >= Alto)
	{
		return M;
	}
	const uint8* P = Datos.GetData() + (int64(V) * Ancho + int64(U)) * Canales;
	M.A = P[0];
	M.B = P[1];
	M.PesoA = P[2] / 255.f;
	// Agua y proteccion: suavizadas entre puntos (el borde de un pueblo no puede ir a escalones de 31 m)
	const int32 X0 = FMath::Clamp(FMath::FloorToInt32(U - 0.5), 0, Ancho - 2);
	const int32 Y0 = FMath::Clamp(FMath::FloorToInt32(V - 0.5), 0, Alto - 2);
	const float Fx = FMath::Clamp(float(U - 0.5 - X0), 0.f, 1.f);
	const float Fy = FMath::Clamp(float(V - 0.5 - Y0), 0.f, 1.f);
	auto Leer = [&](int32 Canal)
	{
		const uint8* Q = Datos.GetData() + (int64(Y0) * Ancho + X0) * Canales + Canal;
		const uint8* R = Q + int64(Ancho) * Canales;
		return FMath::Lerp(FMath::Lerp(float(Q[0]), float(Q[Canales]), Fx), FMath::Lerp(float(R[0]), float(R[Canales]), Fx), Fy) / 255.f;
	};
	M.Agua = Leer(3);
	M.Protegido = Leer(4);
	return M;
}

bool UMapaNaturaleza::Suelo(double X, double Y, FVector& OutPunto, FVector& OutNormal) const
{
	FHitResult Golpe;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(MapaNaturaleza), false);
	FVector Desde(X, Y, 300000.0);
	// Puede haber copas, rocas o casas encima del terreno: se baja hasta encontrarlo
	for (int32 i = 0; i < 6; ++i)
	{
		if (!GetWorld()->LineTraceSingleByObjectType(Golpe, Desde, FVector(X, Y, -60000.0), FCollisionObjectQueryParams(ECC_WorldStatic), Params))
		{
			return false;
		}
		if (Cast<ALandscapeProxy>(Golpe.GetActor()))
		{
			OutPunto = Golpe.ImpactPoint;
			OutNormal = Golpe.ImpactNormal;
			return true;
		}
		if (Golpe.GetComponent())
		{
			Params.AddIgnoredComponent(Golpe.GetComponent());
		}
		else
		{
			Desde.Z = Golpe.ImpactPoint.Z - 10.0;
		}
	}
	return false;
}
