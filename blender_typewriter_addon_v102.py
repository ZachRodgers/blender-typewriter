bl_info = {
    "name": "Typewriter,
    "author": "Zach Rodgers",
    "version": (1, 0, 2),
    "blender": (4, 4, 1),
    "location": "Properties > Object Data > Typewriter",
    "description": "Simple typewriter control for Blender text objects",
    "category": "Object",
}

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty, IntProperty, BoolProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup


def get_active_text_obj(context):
    obj = context.object
    if obj and obj.type == 'FONT':
        return obj
    return None


def cursor_visible(props, scene):
    if not props.show_cursor:
        return False
    if props.blink_interval <= 0:
        return True
    frame = scene.frame_current if scene else 0
    phase = (frame // props.blink_interval) % 2
    return phase == 0


def build_display_text(props, scene):
    source = props.source_text or ""
    visible = max(0, min(props.visible_chars, len(source)))
    body = source[:visible]

    if cursor_visible(props, scene) and visible < len(source):
        body += props.cursor_char or "|"

    return body


def apply_typewriter_to_object(obj, scene=None):
    if not obj or obj.type != 'FONT' or not hasattr(obj, "qtw_props"):
        return

    props = obj.qtw_props
    if not props.enabled:
        return

    body = build_display_text(props, scene)
    if obj.data.body != body:
        obj.data.body = body


@persistent
def frame_change_handler(scene, depsgraph=None):
    for obj in scene.objects:
        if obj.type == 'FONT' and hasattr(obj, "qtw_props") and obj.qtw_props.enabled:
            apply_typewriter_to_object(obj, scene)


class QTW_Properties(PropertyGroup):
    def update_body(self, context):
        obj = self.id_data
        if obj and obj.type == 'FONT' and self.enabled:
            apply_typewriter_to_object(obj, context.scene if context else None)

    def update_enabled(self, context):
        obj = self.id_data
        if not obj or obj.type != 'FONT':
            return

        if self.enabled:
            apply_typewriter_to_object(obj, context.scene if context else None)
        else:
            source = self.source_text or ""
            if source and obj.data.body != source:
                obj.data.body = source

    enabled: BoolProperty(
        name="Enable Typewriter",
        description="Only affect this text object when enabled",
        default=False,
        update=update_enabled,
    )

    source_text: StringProperty(
        name="Source Text",
        description="Full text to reveal",
        default="",
        update=update_body,
        options={'TEXTEDIT_UPDATE'},
    )

    visible_chars: IntProperty(
        name="Visible Characters",
        description="How many characters are currently visible",
        default=0,
        min=0,
        update=update_body,
    )

    show_cursor: BoolProperty(
        name="Show Cursor",
        description="Show a cursor after the revealed text",
        default=False,
        update=update_body,
    )

    cursor_char: StringProperty(
        name="Cursor",
        description="Cursor character",
        default="|",
        maxlen=1,
        update=update_body,
    )

    blink_interval: IntProperty(
        name="Blink Interval",
        description="Frames per cursor on/off state. 0 disables blinking",
        default=0,
        min=0,
        update=update_body,
    )


class QTW_OT_pull_from_current(Operator):
    bl_idname = "qtw.pull_from_current"
    bl_label = "Use Current Text"
    bl_description = "Copy the current displayed text into Source Text"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return get_active_text_obj(context) is not None

    def execute(self, context):
        obj = get_active_text_obj(context)
        props = obj.qtw_props
        props.source_text = obj.data.body
        props.visible_chars = len(props.source_text)
        return {'FINISHED'}


class QTW_OT_reset_reveal(Operator):
    bl_idname = "qtw.reset_reveal"
    bl_label = "Reset Reveal"
    bl_description = "Set visible characters to zero"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return get_active_text_obj(context) is not None

    def execute(self, context):
        obj = get_active_text_obj(context)
        obj.qtw_props.visible_chars = 0
        return {'FINISHED'}


class QTW_OT_fill_reveal(Operator):
    bl_idname = "qtw.fill_reveal"
    bl_label = "Show Full Text"
    bl_description = "Reveal all characters"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return get_active_text_obj(context) is not None

    def execute(self, context):
        obj = get_active_text_obj(context)
        props = obj.qtw_props
        props.visible_chars = len(props.source_text or "")
        return {'FINISHED'}


class QTW_PT_panel(Panel):
    bl_label = "Typewriter"
    bl_idname = "QTW_PT_panel"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "data"

    @classmethod
    def poll(cls, context):
        return get_active_text_obj(context) is not None

    def draw(self, context):
        layout = self.layout
        obj = get_active_text_obj(context)
        props = obj.qtw_props

        layout.prop(props, "enabled")

        col = layout.column(align=True)
        col.enabled = True
        col.prop(props, "source_text", text="")

        row = col.row(align=True)
        row.operator("qtw.pull_from_current", icon='IMPORT')
        row.operator("qtw.reset_reveal", icon='LOOP_BACK')
        row.operator("qtw.fill_reveal", icon='CHECKMARK')

        if not props.enabled:
            box = layout.box()
            box.label(text="This text object is unaffected until enabled.", icon='INFO')
            return

        layout.separator()

        col = layout.column(align=True)
        col.prop(props, "visible_chars")
        col.label(text=f"Total: {len(props.source_text or '')}")

        layout.separator()

        col = layout.column(align=True)
        col.prop(props, "show_cursor")
        if props.show_cursor:
            col.prop(props, "cursor_char")
            col.prop(props, "blink_interval")

        layout.separator()
        box = layout.box()
        box.label(text="Keyframe Visible Characters.", icon='INFO')
        box.label(text="Blink Interval is measured in frames.")
        box.label(text="0 = steady cursor, no blinking.")


classes = (
    QTW_Properties,
    QTW_OT_pull_from_current,
    QTW_OT_reset_reveal,
    QTW_OT_fill_reveal,
    QTW_PT_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Object.qtw_props = PointerProperty(type=QTW_Properties)

    if frame_change_handler not in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.append(frame_change_handler)



def unregister():
    if hasattr(bpy.types.Object, "qtw_props"):
        del bpy.types.Object.qtw_props

    if frame_change_handler in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.remove(frame_change_handler)

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
