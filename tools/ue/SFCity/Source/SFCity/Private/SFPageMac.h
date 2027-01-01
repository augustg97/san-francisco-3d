#pragma once
#include "CoreMinimal.h"
/** The page on a Mac is Apple's own web view, laid over the window of the game. These calls work on the view that shows our page and on no other. */
struct FSFPageMac
{
	/** clear background; while walking the mouse and the keys belong to the game */
	static void Dress(const FString& Page, bool bWalking);
	/** writes the page alone, with its clear background, to a picture; for testing */
	static void Picture(const FString& Page, const FString& File);
	/** feeds key presses to the window of this game, as if typed; for testing */
	static void Type(const FString& Page, const FString& Text);
};
