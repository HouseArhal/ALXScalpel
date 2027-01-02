<!--
Keep this document short & concise,
linking to external resources instead of including content in-line.
See 'release/text/readme.html' for the end user read-me.
-->

<div align="center">
    <h1 style="padding-bottom: 0; margin-bottom: 0">ALXScalpel</h1>
    <h3 style="padding-top: 0; margin-top: 0">ALPHA v0.1</h3>
    <hr>
    <a href="https://discord.gg/44fSbYrzZd">
    <img src="https://img.shields.io/badge/Discord-Join%20Server-5865F2?logo=discord&logoColor=white&style=for-the-badge" alt="Join HouseArhal" />
    </a>

</div> 

### [Tab] Pie Menu: new custom pie menu with automatic mode swapping

- **Vertex/Edge/Face**
- one-click | Smart Pose | <br>
  (automatically finds all the armatures directly in selected objects and gathers any connected armature from the mesh
  selection )
- one-click | Smart Weight Paint | <br>
  (automatically finds the relevant armature for the active mesh and re-orders the selection to instantly enter in
  "posable weight paint" )

### User Clarity (WIP):

- Keymap Visualization and UI<br>
  UI blender-wide rewrite to clearly show the shortcut for each tool
    - STAGE 1: python ui additions
    - STAGE 2: bpy.types.UILayout rewrite for software wide improvements and extensive add-on development expansions
    - STAGE 3: C++ UI Native UI with full bpy access

### Why the project?

why? I don't like the UI and beginners struggle so much because they are adapting to logic-less ui structures, while
add-on developers are forced to resort to bandaids and raw gpu polygons constantly for the sake of willful neglect to
bring people to contribute to blender

I won't, I'll make my own blender instead and go beyond just fixing the original problem that brought me to want to do
this

-----

Blender is the free and open source 3D creation suite.
It supports the entirety of the 3D pipeline—modeling, rigging, animation, simulation, rendering, compositing,
motion tracking and video editing.

![Blender screenshot](https://code.blender.org/wp-content/uploads/2018/12/springrg.jpg "Blender screenshot")

Project Pages
-------------

- [Main Website](https://www.blender.org)
- [Reference Manual](https://docs.blender.org/manual/en/latest/index.html)
- [User Community](https://www.blender.org/community/)

Development
-----------

- [Developer Documentation](https://developer.blender.org/docs/)

License
-------

Blender as a whole is licensed under the GNU General Public License, Version 3.
Individual files may have a different but compatible license.

See [blender.org/about/license](https://www.blender.org/about/license) for details.
