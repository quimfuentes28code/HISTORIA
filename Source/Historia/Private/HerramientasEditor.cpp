#include "HerramientasEditor.h"

#include "Landscape.h"

#if WITH_EDITOR
#include "Editor.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "LandscapeInfo.h"
#include "LandscapeSubsystem.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Modules/ModuleManager.h"
#endif

ALandscape* UHerramientasEditor::CrearLandscapeDesdePng(const FString& RutaPng, FVector Esquina, FVector Escala,
	int32 SeccionesPorComponente, int32 QuadsPorSeccion, UMaterialInterface* Material, int32 TamanoRejilla)
{
#if WITH_EDITOR
	UWorld* Mundo = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
	if (!Mundo)
	{
		UE_LOG(LogTemp, Error, TEXT("CrearLandscapeDesdePng: no hay mundo del editor"));
		return nullptr;
	}

	// Leer el PNG de 16 bits
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *RutaPng))
	{
		UE_LOG(LogTemp, Error, TEXT("CrearLandscapeDesdePng: no se pudo leer %s"), *RutaPng);
		return nullptr;
	}
	IImageWrapperModule& ModuloImagen = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
	TSharedPtr<IImageWrapper> Imagen = ModuloImagen.CreateImageWrapper(EImageFormat::PNG);
	TArray<uint8> Crudo;
	if (!Imagen.IsValid() || !Imagen->SetCompressed(Bytes.GetData(), Bytes.Num()) || !Imagen->GetRaw(ERGBFormat::Gray, 16, Crudo))
	{
		UE_LOG(LogTemp, Error, TEXT("CrearLandscapeDesdePng: %s no es un PNG en gris de 16 bits"), *RutaPng);
		return nullptr;
	}
	const int32 Ancho = Imagen->GetWidth();
	const int32 Alto = Imagen->GetHeight();
	const int32 QuadsPorComponente = SeccionesPorComponente * QuadsPorSeccion;
	if (QuadsPorComponente <= 0 || (Ancho - 1) % QuadsPorComponente != 0 || (Alto - 1) % QuadsPorComponente != 0)
	{
		UE_LOG(LogTemp, Error, TEXT("CrearLandscapeDesdePng: %d x %d no encaja con componentes de %d quads"), Ancho, Alto, QuadsPorComponente);
		return nullptr;
	}

	TArray<uint16> Alturas;
	Alturas.SetNumUninitialized(Ancho * Alto);
	FMemory::Memcpy(Alturas.GetData(), Crudo.GetData(), Alturas.Num() * sizeof(uint16));
	Crudo.Empty();
	Bytes.Empty();

	TMap<FGuid, TArray<uint16>> AlturasPorCapa;
	AlturasPorCapa.Add(FGuid(), MoveTemp(Alturas));
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> CapasMaterial;
	CapasMaterial.Add(FGuid(), TArray<FLandscapeImportLayerInfo>());

	ALandscape* Landscape = Mundo->SpawnActor<ALandscape>(Esquina, FRotator::ZeroRotator);
	if (!Landscape)
	{
		UE_LOG(LogTemp, Error, TEXT("CrearLandscapeDesdePng: no se pudo crear el actor"));
		return nullptr;
	}
	Landscape->LandscapeMaterial = Material;
	Landscape->SetActorRelativeScale3D(Escala);
	Landscape->StaticLightingLOD = FMath::DivideAndRoundUp(FMath::CeilLogTwo((Ancho * Alto) / (2048 * 2048) + 1), (uint32)2);

	Landscape->Import(FGuid::NewGuid(), 0, 0, Ancho - 1, Alto - 1, SeccionesPorComponente, QuadsPorSeccion, AlturasPorCapa,
		*RutaPng, CapasMaterial, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());

	ULandscapeInfo* Info = Landscape->GetLandscapeInfo();
	if (!Info)
	{
		UE_LOG(LogTemp, Error, TEXT("CrearLandscapeDesdePng: el landscape no tiene LandscapeInfo"));
		return Landscape;
	}
	Landscape->SetActorLabel(TEXT("Landscape"));
	Info->UpdateLayerInfoMap(Landscape);

	// Con World Partition: repartir en trozos que se cargan por zonas
	ULandscapeSubsystem* Subsistema = Mundo->GetSubsystem<ULandscapeSubsystem>();
	if (Subsistema && Subsistema->IsGridBased() && TamanoRejilla > 0)
	{
		Subsistema->ChangeGridSize(Info, (uint32)TamanoRejilla);
	}

	UE_LOG(LogTemp, Display, TEXT("CrearLandscapeDesdePng: landscape %d x %d creado"), Ancho, Alto);
	return Landscape;
#else
	return nullptr;
#endif
}
