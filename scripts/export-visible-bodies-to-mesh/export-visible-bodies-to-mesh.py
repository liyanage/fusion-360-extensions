# ExportVisibleBodiesTo3MF.py
# Script: exports all visible bodies in the active design to 3MF files.
# Filename format: "<ComponentName> <BodyName> v<Version>.3mf"

import adsk.core, adsk.fusion, traceback, re
from pathlib import Path

def _sanitize_filename(name: str) -> str:
    # Replace filesystem-illegal chars; trim trailing dots/spaces
    return re.sub(r'[<>:"/\\|?*\x00]', '_', (name or '').strip()).strip().rstrip('.')

def _get_version_number(app: adsk.core.Application) -> int:
    doc = app.activeDocument
    if not doc:
        return 0
    df = doc.dataFile
    try:
        return int(df.versionNumber) if df else 0
    except:
        return 0

def _gather_visible_bodies(design: adsk.fusion.Design):
    vis = []
    root = design.rootComponent

    # Root bodies
    for b in root.bRepBodies:
        try:
            if b.isVisible:
                vis.append(b)
        except:
            pass

    # Bodies in all occurrences
    for occ in root.allOccurrences:
        for b in occ.bRepBodies:
            try:
                if b.isVisible:
                    vis.append(b)
            except:
                pass

    # De-duplicate by entityToken
    seen, uniq = set(), []
    for b in vis:
        t = b.entityToken
        if t not in seen:
            uniq.append(b)
            seen.add(t)
    return uniq

def _ensure_unique_path(path: Path) -> Path:
    """Return a unique Path if a file already exists by adding (2), (3), ..."""
    if not path.exists():
        return path
    base, ext = path.stem, path.suffix
    parent = path.parent
    i = 2
    while True:
        candidate = parent / f"{base} ({i}){ext}"
        if not candidate.exists():
            return candidate
        i += 1

def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox('No active Fusion design.')
            return

        # Choose output folder
        dlg = ui.createFolderDialog()
        dlg.title = 'Choose output folder for 3MF files'
        if dlg.showDialog() != adsk.core.DialogResults.DialogOK:
            return
        out_dir = Path(dlg.folder)

        version = _get_version_number(app)
        bodies = _gather_visible_bodies(design)
        if not bodies:
            ui.messageBox('No visible bodies found.')
            return

        exp = adsk.fusion.ExportManager.cast(design.exportManager)

        exported = 0
        for body in bodies:
            comp_name = _sanitize_filename(body.parentComponent.name or "Component")
            body_name = _sanitize_filename(body.name or 'Body')
            fname = f"{comp_name} {body_name}.3mf"
            fpath = _ensure_unique_path(out_dir / fname)

            # 3MF export options per body
            opts = exp.createC3MFExportOptions(body, str(fpath))
            # opts.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementMedium
            exp.execute(opts)
            exported += 1

        #ui.messageBox(f'3MF export complete.\nFolder: {out_dir}\nFiles written: {exported}')

    except:
        if ui:
            ui.messageBox('Script failed:\n{}'.format(traceback.format_exc()))