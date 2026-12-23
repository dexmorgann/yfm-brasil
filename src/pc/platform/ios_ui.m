/* The iPhone's own screens for ios.c (ios_ui.h), and the program's entry.
 *
 * Host code: Xcode's compiler builds it, outside the pass the game's units go
 * through (build_arm64.py, compile_objective_c), so it sees no address of the
 * game's memory. SDL runs the program inside one callback of the main run
 * loop, which never returns to it: every function here that makes objects has
 * an autorelease pool of its own, or they would pile up for as long as the
 * game runs. */
#import <UIKit/UIKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#define SDL_MAIN_HANDLED /* the entry is below, not one SDL's header makes */
#include <SDL3/SDL_main.h>
#include "ios_ui.h"
#include <stdio.h>
#include <string.h>

int Memories_IosMain(int argc, char **argv); /* ios.c */

int main(int argc, char **argv)
{
    /* SDL starts the app (UIApplicationMain) and calls the game's part once it is up. */
    return SDL_RunApp(argc, argv, Memories_IosMain, NULL);
}

/* `text` into `out`; 0 when it does not fit whole, and then it is cut between two characters. */
static int put(const char *text, char *out, size_t size)
{
    size_t length = text ? strlen(text) : 0, fits = length;
    if (!size) return 0;
    if (fits >= size) {
        fits = size - 1;
        while (fits && ((unsigned char)text[fits] & 0xC0) == 0x80) fits--;
    }
    if (fits) memcpy(out, text, fits);
    out[fits] = '\0';
    return fits == length;
}

/* --- the app's folders ------------------------------------------------ */

int IosUi_Documents(char *path, size_t size)
{
    @autoreleasepool {
        NSString *folder = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
        return folder.length && put(folder.fileSystemRepresentation, path, size);
    }
}

int IosUi_KeepOutOfBackups(const char *path)
{
    @autoreleasepool {
        NSString *name = [NSFileManager.defaultManager stringWithFileSystemRepresentation:path length:strlen(path)];
        NSURL *url = [NSURL fileURLWithPath:name];
        return [url setResourceValue:@YES forKey:NSURLIsExcludedFromBackupKey error:NULL] ? 1 : 0;
    }
}

/* --- where a system screen is shown from ------------------------------- */

static UIWindow *own_window; /* behind the picker while the game has no window yet */

static UIWindowScene *game_scene(void)
{
    UIWindowScene *found = nil;
    for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
        if (![scene isKindOfClass:UIWindowScene.class]) continue;
        found = (UIWindowScene *)scene;
        if (scene.activationState == UISceneActivationStateForegroundActive) break;
    }
    return found;
}

/* The topmost controller of the game's window. SDL's launch window and its message boxes' lie above the normal level;
 * a hidden window is one of theirs that is done. */
static UIViewController *presenter(void)
{
    UIWindowScene *scene = game_scene();
    UIViewController *top = nil;
    for (UIWindow *window in scene.windows) {
        if (window.hidden || !window.rootViewController || window.windowLevel != UIWindowLevelNormal) continue;
        top = window.rootViewController;
        if (window.isKeyWindow) break;
    }
    if (!top && scene) {
        own_window = [[UIWindow alloc] initWithWindowScene:scene];
        own_window.backgroundColor = UIColor.blackColor;
        own_window.rootViewController = [UIViewController new];
        [own_window makeKeyAndVisible];
        top = own_window.rootViewController;
    }
    while (top.presentedViewController && !top.presentedViewController.isBeingDismissed) top = top.presentedViewController;
    return top;
}

static void own_window_done(void)
{
    own_window.hidden = YES;
    own_window = nil;
}

/* --- the file picker --------------------------------------------------- */

static struct {
    int state; /* IOS_PICK_*; IOS_PICK_NONE before the first */
    char path[1200], name[256], why[400];
} pick = {.state = IOS_PICK_NONE};
static UIDocumentPickerViewController *picker;

static void answer(int state)
{
    if (!picker) return; /* answered already: a choice also dismisses the picker */
    picker = nil;
    pick.state = state;
    own_window_done();
}

@interface MemoriesPicker : NSObject <UIDocumentPickerDelegate, UIAdaptivePresentationControllerDelegate>
@end

@implementation MemoriesPicker
- (void)documentPicker:(UIDocumentPickerViewController *)controller didPickDocumentsAtURLs:(NSArray<NSURL *> *)urls
{
    NSURL *url = urls.firstObject;
    (void)controller;
    if (!url) {
        answer(IOS_PICK_NONE);
        return;
    }
    put(url.lastPathComponent.UTF8String, pick.name, sizeof(pick.name));
    if (url.isFileURL && put(url.fileSystemRepresentation, pick.path, sizeof(pick.path))) {
        answer(IOS_PICK_CHOSEN);
        return;
    }
    put("The chosen file's address is too long.", pick.why, sizeof(pick.why));
    answer(IOS_PICK_FAILED);
}

- (void)documentPickerWasCancelled:(UIDocumentPickerViewController *)controller
{
    (void)controller;
    answer(IOS_PICK_NONE);
}

/* Pulled down off the screen instead. */
- (void)presentationControllerDidDismiss:(UIPresentationController *)controller
{
    (void)controller;
    answer(IOS_PICK_NONE);
}
@end

int IosUi_PickFile(char *why, size_t why_size)
{
    static MemoriesPicker *answers; /* the picker keeps no hold of who it answers to */
    @autoreleasepool {
        UIViewController *from;
        if (picker) {
            put("Another file is being chosen.", why, why_size);
            return 0;
        }
        if (!(from = presenter())) {
            put("The game is not on the screen.", why, why_size);
            return 0;
        }
        if (!answers) answers = [MemoriesPicker new];
        /* Any file: a .bin, a .zip or a replay is of a different type with every provider, and the game looks at what it
         * holds. As a copy, so that a file of a cloud drive is brought here first, by the picker, and the game needs no
         * right to read the original. */
        picker = [[UIDocumentPickerViewController alloc] initForOpeningContentTypes:@[ UTTypeData ] asCopy:YES];
        picker.allowsMultipleSelection = NO;
        picker.shouldShowFileExtensions = YES;
        picker.delegate = answers;
        picker.presentationController.delegate = answers;
        pick.state = IOS_PICK_OPEN;
        pick.path[0] = pick.name[0] = pick.why[0] = '\0';
        [from presentViewController:picker animated:YES completion:nil];
        return 1;
    }
}

int IosUi_PickAnswered(void) { return pick.state != IOS_PICK_OPEN; }

int IosUi_PickedFile(char *path, size_t size, char *name, size_t name_size, char *why, size_t why_size)
{
    const int state = pick.state;
    if (state == IOS_PICK_OPEN) return state;
    pick.state = IOS_PICK_NONE;
    if (state == IOS_PICK_CHOSEN) {
        put(pick.name, name, name_size);
        if (!put(pick.path, path, size)) {
            put("The chosen file's address is too long.", why, why_size);
            return IOS_PICK_FAILED;
        }
    } else if (state == IOS_PICK_FAILED) {
        put(pick.why, why, why_size);
    }
    return state;
}

/* The picker's copies are in <tmp>/<the app>-Inbox/. */
void IosUi_ClearPicked(void)
{
    @autoreleasepool {
        NSFileManager *files = NSFileManager.defaultManager;
        NSString *folder = NSTemporaryDirectory();
        for (NSString *name in [files contentsOfDirectoryAtPath:folder error:NULL])
            if ([name hasSuffix:@"-Inbox"]) [files removeItemAtPath:[folder stringByAppendingPathComponent:name] error:NULL];
    }
}

/* --- the share sheet --------------------------------------------------- */

/* The file, and the subject a mail with it has. */
@interface MemoriesShared : NSObject <UIActivityItemSource>
@property(nonatomic, strong) NSURL *url;
@property(nonatomic, copy) NSString *subject;
@end

@implementation MemoriesShared
- (id)activityViewControllerPlaceholderItem:(UIActivityViewController *)controller
{
    (void)controller;
    return self.url;
}

- (id)activityViewController:(UIActivityViewController *)controller itemForActivityType:(UIActivityType)type
{
    (void)controller, (void)type;
    return self.url;
}

- (NSString *)activityViewController:(UIActivityViewController *)controller subjectForActivityType:(UIActivityType)type
{
    (void)controller, (void)type;
    return self.subject;
}
@end

int IosUi_ShareFile(const char *path, const char *subject, char *why, size_t why_size)
{
    @autoreleasepool {
        NSString *name = [NSFileManager.defaultManager stringWithFileSystemRepresentation:path length:strlen(path)];
        UIViewController *from = presenter();
        MemoriesShared *shared = [MemoriesShared new];
        UIActivityViewController *sheet;
        UIPopoverPresentationController *popover;
        if (![NSFileManager.defaultManager fileExistsAtPath:name]) {
            put("The file is not there any more.", why, why_size);
            return 0;
        }
        if (!from) {
            put("The game is not on the screen.", why, why_size);
            return 0;
        }
        shared.url = [NSURL fileURLWithPath:name];
        shared.subject = subject ? @(subject) : @"";
        sheet = [[UIActivityViewController alloc] initWithActivityItems:@[ shared ] applicationActivities:nil];
        /* An iPad shows it as a bubble, which has to come from somewhere: the middle of the screen. */
        popover = sheet.popoverPresentationController;
        popover.sourceView = from.view;
        popover.sourceRect = CGRectMake(CGRectGetMidX(from.view.bounds), CGRectGetMidY(from.view.bounds), 0, 0);
        popover.permittedArrowDirections = 0;
        sheet.completionWithItemsHandler = ^(UIActivityType type, BOOL completed, NSArray *items, NSError *error) {
            (void)type, (void)completed, (void)items, (void)error;
            own_window_done();
        };
        [from presentViewController:sheet animated:YES completion:nil];
        return 1;
    }
}
