#!/usr/bin/env python3
from pathlib import Path

MAKEFILE = Path("package/kernel/mac80211/Makefile")
SENTINEL = "\t# ZWRT-BUILD: Linux 7.3 removed strncpy from net/mac80211/trace.h\n"
SED_LINES = (
    "\t$(SED) '/#include <linux\\/tracepoint\\.h>/a #include <linux/string.h>' "
    "$(PKG_BUILD_DIR)/net/mac80211/trace.h\n"
    "\t$(SED) 's/strncpy(local_vifs\\[i\\]\\.vif\\.vif_name,/"
    "strscpy(local_vifs[i].vif.vif_name,/' "
    "$(PKG_BUILD_DIR)/net/mac80211/trace.h\n"
)


def main() -> None:
    text = MAKEFILE.read_text(encoding="utf-8")
    if SENTINEL in text:
        print("mac80211 trace.h compat hook already present")
        return

    needle = "\t$(Build/Patch)\n"
    if needle not in text:
        raise SystemExit("Unexpected mac80211 Makefile layout: $(Build/Patch) not found")

    MAKEFILE.write_text(
        text.replace(needle, needle + SENTINEL + SED_LINES, 1),
        encoding="utf-8",
    )
    print("Added Linux 7.3 mac80211 trace.h strscpy compatibility hook")


if __name__ == "__main__":
    main()
