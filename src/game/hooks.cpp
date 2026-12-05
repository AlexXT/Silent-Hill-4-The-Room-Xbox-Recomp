// Hooks for Silent Hill 4: The Room (XDK 5849).
//
// This release is fully supported by the SDK's 5849 layout and symbol set,
// so no early-boot hardware or D3D workarounds are needed.
#include "xdk/hle.h"

X86_EXTERN_FUNC(__imp__sub_0001F860);

// The movie player's per-frame update: it decodes the next XMV frame into one of two surfaces and
// returns the surface to draw, or 0 when no frame was ready - the screen then shows the cleared
// black back buffer, which on this port flickers because the software XMV decoder is slower than
// the 30 Hz frame. Hold the last decoded surface instead (the player's +0x38, the same value a
// ready frame returns); the player's +0x44 is -1 once a movie is closed, so a stale surface is
// never drawn after its movie ended.
X86_FUNC(sub_0001F860) {
    uint32_t player = ctx.ecx;
    __imp__sub_0001F860(ctx, base);
    if (!ctx.eax && int32_t(kernel::R32(player + 0x44)) >= 0 && kernel::R32(player + 0x38))
        ctx.eax = kernel::R32(player + 0x38);
}
