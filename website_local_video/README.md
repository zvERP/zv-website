# Website Local Video

Upload and embed local videos in the Website Builder.

## Usage

Drop the **Local Video** block (snippet menu, *Content* group) on a page: the
file picker opens immediately, and the *Upload / replace* button stays
available to change the video later. The options panel also lets you choose
the width, the aspect ratio, the fit and the player behaviour (controls,
autoplay, loop, muted).

The video is stored as a private `ir.attachment` linked to the current
website. It is served by `/website_local_video/content/<id>?access_token=...`
only: the generic `/web/content/<id>` route never exposes it, so the file is
not enumerable and cannot be downloaded by guessing an attachment id.

Uploads go to `/website_local_video/upload`, are limited to MP4, WebM, OGG,
MOV and M4V, and honour `website_local_video.max_file_size_mb` (default
100 MB). Only website editors can upload.

## Odoo 18.0 notes

The module was migrated from 16.0 without behaviour changes. Two things had
to follow the rewritten Website Builder of Odoo 17+:

* The snippet is registered on `<snippets id="snippet_structure">` and
  declares `group="content"`, the group (tab) it belongs to in the new snippet
  dialog. In 16.0 it was appended to the `o_panel_body` of the *Structure*
  panel.
* The editor JavaScript now imports `@web/legacy/js/public/public_widget`,
  `@web_editor/js/editor/snippets.options`, `@web/core/l10n/translation` and
  `@web/core/confirmation_dialog/confirmation_dialog` (the `web.public.widget`,
  `web_editor.snippets.options`, `web.core`, `web.ajax` and `web.Dialog`
  modules no longer exist). The upload is sent with `FormData` and `fetch`,
  including the CSRF token, because the legacy `ajax.post` helper is gone.
