#include "HistoriaGameMode.h"

#include "HistoriaCharacter.h"
#include "HistoriaGameState.h"
#include "HistoriaHUD.h"

AHistoriaGameMode::AHistoriaGameMode()
{
	DefaultPawnClass = AHistoriaCharacter::StaticClass();
	GameStateClass = AHistoriaGameState::StaticClass();
	HUDClass = AHistoriaHUD::StaticClass();
}
