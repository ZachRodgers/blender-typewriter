bl_info = {
    "name": "Typewriter Addon",
    "author": "Zach Rodgers",
    "version": (1, 0, 0),
    "blender": (4, 0, 0),
    "location": "Object Data Properties > Typewriter",
    "description": "Simple typewriter effect for text objects",
    "category": "Object",
}

import bpy
from bpy.app.handlers import persistent

_CURSOR_CHAR = "|"


def get_display_text(props, frame_current):
    text = props.source_text or ""
    n = max(0, min(props.visible_characters, len(text)))
    display = text[:n]

    if props.show_cursor:
        show_cursor_now = True
        if props.blink_interval > 0:
            show_cursor_now = ((frame_current // props.blink_interval) % 2) == 0
        if show_cursor_now:
            display += _CURSOR_CHAR

    return display


def refresh_textcurve(text_curve, frame_current):
    props = text_curve.typewriter_props

    if not props.enable_typewriter:
        if props.source_text and text_curve.body != props.source_text:
            text_curve.body = props.source_text
        return

    display = get_display_text(props, frame_current)
    if text_curve.body != display:
        text_curve.body = display


def update_typewriter(self, context):
    scene = context.scene if context and context.scene else None
    frame = scene.frame_current if scene else 0
    refresh_textcurve(self.id_data, frame)


def on_toggle(self, context):
    text_curve = self.id_data

    if self.enable_typewriter:
        current_body = text_curve.body or ""
        if not self.source_text:
            self.source_text = current_body
        self.visible_characters = len(self.source_text)
    else:
        if self.source_text:
            text_curve.body = self.source_text

    scene = context.scene if context and context.scene else None
    frame = scene.frame_current if scene else 0
    refresh_textcurve(text_curve, frame)


class TYPEWRITER_PG_Properties(bpy.types.PropertyGroup):
    enable_typewriter: bpy.props.BoolProperty(
        name="Enable Typewriter",
        description="Enable typewriter effect for this text object only",
        default=False,
        update=on_toggle,
    )

    source_text: bpy.props.StringProperty(
        name="Source Text",
        description="Stored full text",
        default="",
        options={'HIDDEN'},
    )

    visible_characters: bpy.props.IntProperty(
        name="Visible Characters",
        description="How many characters are currently visible",
        default=0,
        min=0,
        update=update_typewriter,
    )

    show_cursor: bpy.props.BoolProperty(
        name="Show Cursor",
        description="Show a cursor after the visible text",
        default=False,
        update=update_typewriter,
    )

    blink_interval: bpy.props.IntProperty(
        name="Blink Interval",
        description="Cursor blink interval in frames. 0 disables blinking",
        default=0,
        min=0,
        update=update_typewriter,
    )


class TYPEWRITER_OT_UseCurrentText(bpy.types.Operator):
    bl_idname = "typewriter.use_current_text"
    bl_label = "Use Current Text"
    bl_description = "Store the current text as the source text for the typewriter"

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj and obj.type == 'FONT'

    def execute(self, context):
        text_curve = context.object.data
        props = text_curve.typewriter_props
        props.source_text = text_curve.body
        props.visible_characters = len(props.source_text)
        if props.enable_typewriter:
            refresh_textcurve(text_curve, context.scene.frame_current)
        return {'FINISHED'}


class TYPEWRITER_PT_Panel(bpy.types.Panel):
    bl_label = "Typewriter"
    bl_idname = "TYPEWRITER_PT_panel"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "data"

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj and obj.type == 'FONT'

    def draw_header(self, context):
        props = context.object.data.typewriter_props
        self.layout.prop(props, "enable_typewriter", text="")

    def draw(self, context):
        layout = self.layout
        text_curve = context.object.data
        props = text_curve.typewriter_props

        layout.operator("typewriter.use_current_text", icon='TEXT')

        col = layout.column()
        col.enabled = props.enable_typewriter
        col.prop(props, "visible_characters")

        row = col.row(align=True)
        row.prop(props, "show_cursor")
        row.prop(props, "blink_interval")

        if not props.source_text:
            layout.label(text="Click 'Use Current Text' first.", icon='INFO')


@persistent
def typewriter_frame_change_handler(scene):
    for obj in scene.objects:
        if obj.type == 'FONT':
            refresh_textcurve(obj.data, scene.frame_current)


classes = (
    TYPEWRITER_PG_Properties,
    TYPEWRITER_OT_UseCurrentText,
    TYPEWRITER_PT_Panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)

    bpy.types.Curve.typewriter_props = bpy.props.PointerProperty(type=TYPEWRITER_PG_Properties)

    handlers = bpy.app.handlers.frame_change_post
    if typewriter_frame_change_handler not in handlers:
        handlers.append(typewriter_frame_change_handler)


def unregister():
    handlers = bpy.app.handlers.frame_change_post
    if typewriter_frame_change_handler in handlers:
        handlers.remove(typewriter_frame_change_handler)

    del bpy.types.Curve.typewriter_props

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
