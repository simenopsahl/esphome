# Styles

LVGL style definitions for pages, containers, dashboard tiles, and modal pop-ups.
Loaded automatically via `style_definitions: !include_dir_merge_list styles` in [`../main.yaml`](../main.yaml).

| File | Styles | Purpose |
| :--- | :--- | :--- |
| [`page_styles.yaml`](page_styles.yaml) | `page_style` | Base canvas (`c_black`) with header/footer padding |
| [`container_styles.yaml`](container_styles.yaml) | `container_style` | Transparent full-size page inner container with responsive padding |
| [`tile_styles.yaml`](tile_styles.yaml) | `tile_style`, `tile_chip_style` | Shared dashboard card (`c_bg_p`, 1 px `c_bg_s` border, `radius: 16`, `tile_pad_x`/`tile_pad_y`) and top-right chip (`c_bg_s`, 1 px border) |
| [`popup_styles.yaml`](popup_styles.yaml) | `popup_backdrop_style`, `popup_card_style` | Full-screen `lvgl.top_layer` dim backdrop (`c_black` @ `65%`) and modal card (`c_bg_p`, 2 px `c_bg_s` border, `radius: 22`) |
