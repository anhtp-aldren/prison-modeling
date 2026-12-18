---
name: free-fire-achievement-icons
description: Generate or revise original solid-white Free Fire-style achievement icon sprites for the Prison Modeling project. Use for standalone Craftland achievement badges with faceted diamond frames and optional tier tags.
---

# Free Fire-style achievement icons

Generate one original HUD pictogram for the achievement. Choose a motif that reads at 42 × 42 px. Use any supplied game art as a reference for visual density and shape language. The [Bounty Hunter example](../../../icons/achievements/bounty-hunter-diamond/bounty-hunter-square-blue-white.png) shows the project's default proportions and frame weight.

## Art direction

- Use a four-sided diamond with chamfered tips and a visible silhouette as wide as it is tall. Make the outside border from thick, solid segments with small intentional breaks and filled side tabs. Use thinner inset braces sparingly.
- Keep the central pictogram bold and simple. Use one flat, pure white fill (`#FFFFFF`) across the pictogram and frame. Use transparency for cutouts and antialiased edges.
- Keep the background and negative space transparent. The default sprite has no level tag, label, glow, or backing plate.
- For requested tier variants, reuse the same white motif. Add white bottom-point tags with one, two, or three chevrons when requested.

## Generate and export

1. Use ImageGen with transparent background enabled. Ask for a single centered sprite with generous clear margins, solid white artwork, a strong core motif, and the frame above. For a revision, supply the current original asset as the edit target. If a game screenshot is supplied, describe which visual traits it illustrates.
2. Inspect the result over a dark background at full size and at 42 × 42 px. Check that the outer rails stay distinct, the silhouette reads, and the cutouts remain clear. Correct the artwork before exporting if details merge or the background becomes opaque.
3. On Windows, normalize an approved render with [Export-AchievementIcon.ps1](scripts/Export-AchievementIcon.ps1). It sets every visible pixel to pure white and preserves its alpha. Run it from the project root and choose a new descriptive path under `icons/achievements/`. The defaults are a transparent 256 × 256 PNG with a centered 218 × 218 px visible silhouette. Use `-CanvasSize` and `-ArtworkSize` when the user specifies other dimensions.

   ```powershell
   pwsh -File .agents/skills/free-fire-achievement-icons/scripts/Export-AchievementIcon.ps1 -InputPath <generated-png> -OutputPath icons/achievements/<achievement>-icon.png
   ```

4. Deliver the standalone PNG. Save any requested mockup or dark-background preview under `achivement/`.
