#include "SFPageMac.h"
#if PLATFORM_MAC
#include "Misc/Paths.h"
#include "Mac/CocoaThread.h"
#import <AppKit/AppKit.h>
#import <WebKit/WebKit.h>

/** lies over the page while you walk, so that a click does not reach the page a second time */
@interface SFWalkShield : NSView
@end
@implementation SFWalkShield
- (NSView*)hitTest:(NSPoint)P { return [super hitTest:P] ? self : nil; }
- (BOOL)acceptsFirstMouse:(NSEvent*)E { return YES; }
- (void)mouseDown:(NSEvent*)E {}
- (void)mouseUp:(NSEvent*)E {}
- (void)mouseDragged:(NSEvent*)E {}
- (void)rightMouseDown:(NSEvent*)E {}
- (void)rightMouseUp:(NSEvent*)E {}
- (void)scrollWheel:(NSEvent*)E {}
@end

static WKWebView* FindPage(NSView* V, NSString* Start)
{
	if ([V isKindOfClass:[WKWebView class]]) { NSURL* U = ((WKWebView*)V).URL; return U && [U.absoluteString hasPrefix:Start] ? (WKWebView*)V : nil; }
	for (NSView* C in V.subviews) if (WKWebView* W = FindPage(C, Start)) return W;
	return nil;
}
static void WithPage(const FString& Page, void (^Do)(WKWebView*))
{
	FString Start = Page; int32 I; if (Start.FindChar(TEXT('?'), I)) Start.LeftInline(I); NSString* S = [[NSString alloc] initWithUTF8String:TCHAR_TO_UTF8(*Start)]; void (^Work)(WKWebView*) = [Do copy];
	dispatch_async(dispatch_get_main_queue(), ^{ for (NSWindow* N in NSApp.windows) if (WKWebView* W = FindPage(N.contentView, S)) { Work(W); break; } [S release]; [Work release]; });
}

void FSFPageMac::Dress(const FString& Page, bool bWalking)
{
	WithPage(Page, ^(WKWebView* W) {
		[W setValue:@NO forKey:@"drawsBackground"]; W.underPageBackgroundColor = NSColor.clearColor;
		NSView* Box = W.superview; NSView* Shield = nil; for (NSView* C in Box.subviews) if ([C isKindOfClass:[SFWalkShield class]]) Shield = C;
		if (bWalking && !Shield) { Shield = [[[SFWalkShield alloc] initWithFrame:Box.bounds] autorelease]; Shield.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable; [Box addSubview:Shield]; }
		if (!bWalking) [Shield removeFromSuperview];
		[W.window makeFirstResponder:bWalking ? W.window.contentView : W];
	});
}

void FSFPageMac::Picture(const FString& Page, const FString& File)
{
	NSString* F = [[NSString alloc] initWithUTF8String:TCHAR_TO_UTF8(*File)];
	WithPage(Page, ^(WKWebView* W) {
		[W takeSnapshotWithConfiguration:nil completionHandler:^(NSImage* Image, NSError* Error) {
			if (Image) { NSBitmapImageRep* B = [NSBitmapImageRep imageRepWithData:Image.TIFFRepresentation]; [[B representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:F atomically:YES]; } [F release];
		}];
	});
}

// a window in the background gets no keys from macOS; its page is then given them directly
void FSFPageMac::Type(const FString& Page, const FString& Text)
{
	NSString* T = [[NSString alloc] initWithUTF8String:TCHAR_TO_UTF8(*Text)];
	WithPage(Page, ^(WKWebView* W) {
		static const char* Keys = "asdfhgzxcv\x01" "bqweryt123465=97-80]ou[ip\rlj'k;\\,/nm.\t "; NSInteger N = W.window.windowNumber;
		for (NSUInteger I = 0; I < T.length; ++I) { NSString* C = [T substringWithRange:NSMakeRange(I, 1)]; const char* At = strchr(Keys, tolower(C.UTF8String[0])); if (!At) continue;
			for (NSEventType K : {NSEventTypeKeyDown, NSEventTypeKeyUp}) { NSEvent* E = [NSEvent keyEventWithType:K location:NSZeroPoint modifierFlags:0 timestamp:NSProcessInfo.processInfo.systemUptime + I * .01 windowNumber:N context:nil characters:C charactersIgnoringModifiers:C isARepeat:NO keyCode:(unsigned short)(At - Keys)]; if (NSApp.active || W.window.firstResponder != W) [NSApp postEvent:E atStart:NO]; else [W.window sendEvent:E]; } }
		[T release];
	});
}
#else
void FSFPageMac::Type(const FString&, const FString&) {}
void FSFPageMac::Dress(const FString&, bool) {}
void FSFPageMac::Picture(const FString&, const FString&) {}
#endif
