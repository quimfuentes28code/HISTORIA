#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "MapaNaturaleza.generated.h"

/** Biomas del Gran Continente. El orden es el de BIOMAS en Tools/mapa_naturaleza.py (no cambiar uno sin el otro). */
UENUM(BlueprintType)
enum class EBioma : uint8
{
	Nada, BosqueEste, BosqueMuerto, Canon, Cerezos, Colgante, Cordillera, Desierto, Glaciar, Islas, Jungla, LlanuraNevada,
	LlanuraOeste, MontanaOeste, Pantano, Pinar, PraderaEste, Sabana, Taiga, Volcanico, MAX
};

/** Lo que hay en un punto del mapa. */
struct FMuestraNaturaleza
{
	uint8 A = 0;               // bioma principal (0 = mar)
	uint8 B = 0;               // segundo bioma, en las zonas de transicion
	float PesoA = 1.f;
	float Agua = 0.f;          // 1 = en la orilla, 0 = a mas de 250 m
	float Protegido = 0.f;     // 1 = ciudad, aldea, casa o camino

	/** Media de una tabla por bioma (19 valores, sin "Nada"). Tabla vacia = 1 en todas partes. */
	float Valor(const TArray<float>& Tabla) const
	{
		if (Tabla.Num() == 0)
		{
			return 1.f;
		}
		const float Va = Tabla.IsValidIndex(A - 1) ? Tabla[A - 1] : 0.f;
		const float Vb = Tabla.IsValidIndex(B - 1) ? Tabla[B - 1] : 0.f;
		return B == 0 ? Va : Va * PesoA + Vb * (1.f - PesoA);
	}

	float Peso(EBioma Bioma) const
	{
		return (A == uint8(Bioma) ? (B == 0 ? 1.f : PesoA) : 0.f) + (B == uint8(Bioma) && B != 0 ? 1.f - PesoA : 0.f);
	}
};

/**
 * Mapa de biomas, agua y zonas protegidas (Content/DatosJuego/naturaleza.bin, lo crea Tools/mapa_naturaleza.py).
 * Todo lo vivo le pregunta aqui: plantas, animales, tiempo y sonidos. Asi las ciudades se protegen en un solo sitio.
 */
UCLASS()
class UMapaNaturaleza : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Coleccion) override;

	bool HayMapa() const { return Ancho > 0; }
	FMuestraNaturaleza Muestra(double X, double Y) const;

	/** Altura del terreno (sin arboles ni casas). false si no hay suelo cargado. */
	bool Suelo(double X, double Y, FVector& OutPunto, FVector& OutNormal) const;

	/** El mar, los lagos, el oasis y el pantano estan todos a esta altura. */
	static constexpr double NivelAgua = 0.0;

private:
	TArray<uint8> Datos;
	int32 Ancho = 0;
	int32 Alto = 0;
};
