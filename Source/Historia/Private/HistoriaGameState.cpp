#include "HistoriaGameState.h"

#include "Engine/World.h"
#include "Historia.h"
#include "LugarDescubrible.h"

void AHistoriaGameState::RegistrarLugar(ALugarDescubrible* Lugar)
{
	if (Lugar)
	{
		Lugares.AddUnique(Lugar);
	}
}

void AHistoriaGameState::MarcarDescubierto(ALugarDescubrible* Lugar)
{
	if (!Lugar)
	{
		return;
	}
	++Descubiertos;
	UltimoDescubierto = Lugar->Nombre;
	MomentoUltimoDescubierto = GetWorld()->GetTimeSeconds();
	UE_LOG(LogHistoria, Log, TEXT("Lugar descubierto: %s (%d/%d)"), *Lugar->Nombre.ToString(), Descubiertos, Lugares.Num());
}
