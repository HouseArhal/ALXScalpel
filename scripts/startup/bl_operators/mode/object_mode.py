from enum import StrEnum

import bpy


class TD_ObjectTypes(StrEnum):
    MESH = "MESH"
    CURVE = "CURVE"
    SURFACE = "SURFACE"
    META = "META"
    FONT = "FONT"
    CURVES = "CURVES"
    POINTCLOUD = "POINTCLOUD"
    VOLUME = "VOLUME"
    GPENCIL = "GPENCIL"
    GREASEPENCIL = "GREASEPENCIL"
    ARMATURE = "ARMATURE"
    LATTICE = "LATTICE"
    EMPTY = "EMPTY"
    LIGHT = "LIGHT"
    LIGHT_PROBE = "LIGHT_PROBE"
    CAMERA = "CAMERA"
    SPEAKER = "SPEAKER"

    def __eq__(self, other):
        return self.value == other

    @classmethod
    def elements(cls) -> list["TD_ObjectTypes"]:
        return list(cls)

    @classmethod
    def values(cls) -> list[str]:
        return [member.value for member in cls]


# TODO OPTIMIZE (var := object) statements
# TODO MODE GLOBAL add persistent "previous_selection" to restore to when going back into object mode


class ALX_OT_ObjectMode_SetToObject(bpy.types.Operator):
    bl_label = ""
    bl_description = "Enter [Object Mode]"
    bl_idname = "alx.operator_set_to_object_mode"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        return context.mode != "OBJECT"

    def execute(self, context):
        bpy.ops.object.mode_set(mode="OBJECT")
        return {"FINISHED"}


# COMPLETED
class ALX_OT_ObjectMode_SetToPose(bpy.types.Operator):
    bl_label = ""
    bl_description = (
        "Enter [Pose Mode] | Applies: (#Selection-Wide, #Smart-Selection)\n\n"
        "-[#Selection-Wide] Enter [Pose Mode] for the/all [Active/Selected Armature(s)]\n"
        "-[#Smart-Selection] gathers [Armatures] of all [Selected Meshes] that have an [Armature Modifier] regardless if [Armatures] are in [Selected Objects]"
    )
    bl_idname = "alx.operator_set_to_pose_mode"
    bl_options = {"REGISTER"}

    armatures: tuple = ()

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        try:
            if selected_objects := context.selected_objects:
                # noinspection PyStatementEffect
                selected_objects[0]

                cls.armatures = tuple(
                    (
                        selected_object
                        for selected_object in selected_objects
                        if (selected_object if selected_object.type == "ARMATURE" else selected_object.find_armature())
                    )
                )
                # noinspection PyStatementEffect
                cls.armatures[0]
            return True

        except IndexError:
            return False

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        if (view_layer := context.view_layer) is not None:
            for armature in self.armatures:
                armature.hide_set(False, view_layer=view_layer)
                armature.hide_viewport = False

                armature.select_set(True, view_layer=view_layer)
            view_layer.objects.active = self.armatures[0]

            bpy.ops.object.mode_set(mode="POSE")

        return {"FINISHED"}


# COMPLETED
class ALX_OT_ObjectMode_SetToPaintWeight(bpy.types.Operator):
    bl_label = ""
    bl_description = (
        "Enter Hybrid Weight Paint Mode | Applies: (#Selection-Wide, #Smart-Selection)\n\n"
        "-[#Selection-Wide] Enter [Weight Paint Mode] for the/all [Active/Selected Mesh(es)]\n"
        "-[#Smart-Selection] gathers [Armatures] of all [Selected Meshes]"
    )
    bl_idname = "alx.operator_set_to_paint_weight_mode"
    bl_options = {"REGISTER"}

    mesh: bpy.types.Object | None = None
    armature: bpy.types.Object | None = None

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        try:
            if selected_objects := context.selected_objects:
                # noinspection PyStatementEffect
                selected_objects[0]

                if (active_object := context.active_object) and active_object.type == "MESH":
                    return True

                for selected_object in selected_objects:
                    if selected_object.type == "MESH":
                        return True

            return False
        except IndexError:
            return False

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        if (active_object := context.active_object) is not None and (view_layer := context.view_layer) is not None:
            if active_object.type == "MESH":
                self.mesh = active_object
                self.armature = active_object.find_armature()

                if self.armature is not None:
                    self.armature.hide_set(False, view_layer=view_layer)
                    self.armature.hide_viewport = False

                    self.armature.select_set(True, view_layer=view_layer)

            elif active_object.type == "ARMATURE":
                for selected_object in context.selected_objects:
                    if selected_object.type == "MESH":
                        self.mesh = selected_object
                        self.armature = selected_object.find_armature()

                        if (armature := self.armature) is not None and self.armature is active_object:
                            armature.hide_set(False, view_layer=view_layer)
                            armature.hide_viewport = False

                            armature.select_set(True, view_layer=view_layer)
                            view_layer.objects.active = selected_object
                            break

        if (self.armature is not None) or (self.mesh is not None):
            bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
        return {"FINISHED"}


# COMPLETED
class ALX_OT_ObjectMode_SetToEditMesh(bpy.types.Operator):
    bl_label = ""
    bl_description = (
        "Enter Mesh Edit Mode | (#Selection-Wide, #Smart-Selection)\n\n"
        "-[#Selection-Wide] Enter [Edit Mode] for the/all [Active/Selected Mesh(es)]\n"
        "-[#Smart-Selection] Ignores any other type of object in [Selected Objects]"
    )
    bl_idname = "alx.operator_set_to_edit_mesh_mode"
    bl_options = {"REGISTER"}

    meshes: tuple = ()
    target_selection_mode: bpy.props.StringProperty(name="", default="", options={"HIDDEN"})  # type: ignore

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        try:
            if selected_objects := context.selected_objects:
                # noinspection PyStatementEffect
                selected_objects[0]
                cls.meshes = tuple(
                    (selected_object for selected_object in selected_objects if selected_object.type == "MESH")
                )
                # noinspection PyStatementEffect
                cls.meshes[0]

                return True
            return False
        except IndexError:
            return False

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        if (
            self.target_selection_mode in ["VERT", "EDGE", "FACE"]
            and (active_object := context.active_object) is not None
            and (view_layer := context.view_layer) is not None
        ):
            if active_object.type != "MESH":
                view_layer.objects.active = self.meshes[0]

            bpy.ops.object.mode_set_with_submode(mode="EDIT", mesh_select_mode={self.target_selection_mode})
        return {"FINISHED"}


class ALX_OT_ObjectMode_SetToEditGeneric(bpy.types.Operator):
    bl_label = ""
    bl_idname = "alx.operator_set_to_edit_generic_mode"
    bl_options = {"REGISTER"}

    target_object_type: bpy.props.StringProperty(name="", default="", options={"HIDDEN"})  # type: ignore
    target_selection_mode: bpy.props.StringProperty(name="", default="", options={"HIDDEN"})  # type: ignore

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        try:
            # noinspection PyStatementEffect
            context.selected_objects[0]
            return bool(context.active_object)

        except IndexError:
            return False

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        if self.target_object_type in TD_ObjectTypes.values():
            if (active_object := context.active_object) is not None and (view_layer := context.view_layer) is not None:
                match self.target_object_type:

                    case TD_ObjectTypes.ARMATURE:
                        if self.target_selection_mode == "":
                            armature_selection_override = tuple(
                                filter(
                                    lambda __armature: __armature is not None,
                                    (
                                        (
                                            selected_object
                                            if (selected_object.type == TD_ObjectTypes.ARMATURE)
                                            else selected_object.find_armature()
                                        )
                                        for selected_object in context.selected_objects
                                        if (selected_object is not None)
                                        and (selected_object.type in [TD_ObjectTypes.ARMATURE, TD_ObjectTypes.MESH])
                                    ),
                                )
                            )

                            for armature in armature_selection_override:
                                armature.hide_set(False, view_layer=context.view_layer)
                                armature.hide_viewport = False
                                armature.select_set(True)

                                if active_object.type != TD_ObjectTypes.ARMATURE:
                                    view_layer.objects.active = armature

                            try:
                                # noinspection PyStatementEffect
                                context.selected_objects[0]

                                if active_object.type == TD_ObjectTypes.ARMATURE:
                                    bpy.ops.object.mode_set(mode="EDIT")
                            except IndexError:
                                return {"CANCELLED"}
                            return {"FINISHED"}

                    case v if v in [
                        TD_ObjectTypes.CURVE,
                        TD_ObjectTypes.SURFACE,
                        TD_ObjectTypes.META,
                        TD_ObjectTypes.FONT,
                        TD_ObjectTypes.LATTICE,
                    ]:
                        if self.target_selection_mode == "":
                            for selected_object in context.selected_objects:
                                if active_object.type == self.target_object_type:
                                    view_layer.objects.active = selected_object
                                    bpy.ops.object.mode_set(mode="EDIT")
                                    break

                        return {"FINISHED"}

                    case TD_ObjectTypes.GPENCIL | TD_ObjectTypes.GREASEPENCIL:
                        if bpy.app.version[0] == 4 and bpy.app.version[1] <= 2:
                            if self.target_selection_mode in ["POINT", "STROKE", "SEGMENT"]:
                                for selected_object in context.selected_objects:
                                    if active_object.type == TD_ObjectTypes.GPENCIL:
                                        view_layer.objects.active = selected_object
                                        break

                                if active_object.type == TD_ObjectTypes.GPENCIL:
                                    bpy.ops.object.mode_set(mode="EDIT_GPENCIL")
                                    context.scene.tool_settings.gpencil_selectmode_edit = self.target_selection_mode

                        if bpy.app.version[0] >= 4 and bpy.app.version[1] >= 3:
                            if self.target_selection_mode in ["POINT", "STROKE", "SEGMENT"]:
                                for selected_object in context.selected_objects:
                                    if (view_layer := context.view_layer) is not None:
                                        view_layer.objects.active = selected_object

                                    if (
                                        active_object := context.active_object
                                    ) is not None and active_object.type == TD_ObjectTypes.GREASEPENCIL:
                                        break

                                if (
                                    (len(context.selected_objects) > 0)
                                    and (active_object := context.active_object) is not None
                                    and active_object.type == TD_ObjectTypes.GREASEPENCIL
                                ):
                                    bpy.ops.object.mode_set(mode="EDIT")
                                    context.scene.tool_settings.gpencil_selectmode_edit = self.target_selection_mode

                        return {"FINISHED"}

        return {"FINISHED"}


class ALX_OT_ObjectMode_SetToSculpt(bpy.types.Operator):
    bl_label = ""
    bl_description = "Enter Sculpt Mode | Active Mesh Only"
    bl_idname = "alx.operator_set_to_sculpt_mode"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        return (active_object := context.active_object) is not None and active_object.type == TD_ObjectTypes.MESH

    # TODO MAKE SELECTION WIDE
    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        if (active_object := context.active_object) is not None and active_object.type == "MESH":
            bpy.ops.object.mode_set(mode="SCULPT")

        return {"FINISHED"}


class ALX_OT_ObjectMode_SetToPaintTexture(bpy.types.Operator):
    bl_label = ""
    bl_idname = "alx.operator_set_to_paint"
    bl_options = {"REGISTER"}

    target_paint_mode: bpy.props.StringProperty(default="VERTEX_PAINT", options={"HIDDEN"})  # type: ignore

    @classmethod
    def poll(cls, context):
        return (mesh := context.active_object) is not None and mesh.type == "MESH"

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        match self.target_paint_mode:
            case "VERTEX_PAINT":
                bpy.ops.object.mode_set(mode="VERTEX_PAINT")
            case "TEXTURE_PAINT":
                bpy.ops.object.mode_set(mode="TEXTURE_PAINT")

        return {"FINISHED"}
