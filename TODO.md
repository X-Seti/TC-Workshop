#this belongs in root /TODO.md - Version: 6
# X-Seti - November 17 2026 - TC Workshop - TODO
- Low priority: modern AmigaOS 3.9 style icon set (SVG, 48-64px) as a switchable theme; drawer, project, tool, disk, text, image, archive, audio first.
- Morosa subsystem: stage 2, intuition and graphics shim in Qt with Amiga borders. A program that asks for its own public screen gets a new window instead.
- Morosa subsystem: stage 3, own engine only, no Amiberry. Native exec, dos, intuition, graphics libraries; stock Workbench Libs, Fonts, Devs in AmiSys.
- Morosa subsystem: stage 4, custom chip emulation (Agnus, Denise, Paula, CIA) so games and demos that hit the hardware run in the engine.
- Morosa: gadtools, BOOPSI NewObjectA, gadgets/menus, GetScreenDrawInfo, InitArea, asl, commodities, expansion, ExAll; execPrivate17 semantics unknown (returns 0); GUI console input; stage-4 chip files.
- Morosa hardware: audio device output and modulation, Gayle IDE/PCMCIA.
- Morosa Lisa: sprite widths (FMODE), BPLCON4 sprite banks, AGA scroll bits, border blank, genlock.
- Morosa Akiko: CD-ROM transfer, subcode, CD drive image support.
- Morosa CDTV: CD controller command protocol, DMAC DMA transfer, CD media, NVRAM, extended ROM.
- Morosa A3000/A4000/A4000D/A4000T chips: Buster/Super Buster (Zorro III), Super DMAC + WD33C93 SCSI (A3000), NCR 53C710 SCSI (A4000T), Amber, Fat Gary timeouts, Ramsey refresh/burst. Chip RAM paging.
- Morosa PPC: PowerPC 603e core for Cyberstorm PPC/Blizzard PPC, 68k-PPC bridge. Ask Keith first.
- Morosa SCSI: NCR 53C710 SCRIPTS engine (A4000T) and WD33C93 + Super DMAC (A3000) need the datasheets. SCSI disk target done (morosa_scsi.py). Ask Keith for datasheets.
- Phone: Apps view (size of each app, remove, save a copy of the .apk).
- Phone: carry the shared file changes to IMG Factory (twin_copy_column, archive_open, imgfactory_svg_icons, dragdrop_functions, phone_fs, transfer_ask, transfer_job) so matching does not undo them.
- Game archives: add, replace and delete files inside (rebuild with a backup, as IMG Factory does).
- Game archives: Chinatown Wars - look at what is inside the DS, PSP and phone versions and read its own formats.
