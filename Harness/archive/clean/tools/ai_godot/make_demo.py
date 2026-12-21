"""Create a separate, disposable Godot fixture; never overwrite an existing directory."""
from pathlib import Path
import argparse, json, shutil, sys

HERE=Path(__file__).resolve().parent
PROJECT= '''; AI harness disposable fixture
config_version=5

[application]
config/name="AI Harness Demo"
run/main_scene="res://demo.tscn"

[display]
window/size/viewport_width=480
window/size/viewport_height=300
window/size/window_width_override=480
window/size/window_height_override=300

[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
textures/default_filters/use_nearest_mipmap_filter=false
'''
PLAYER='''extends CharacterBody2D

@export var speed: float = 120.0
@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

func _physics_process(_delta: float) -> void:
	velocity = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down") * speed
	move_and_slide()
	if velocity.length() > 0.0:
		sprite.play(&"walk")
	else:
		sprite.stop()
'''
UI='''extends Node2D

func _on_button_pressed() -> void:
	$UI/Status.text = "Clicked"
'''
SCENE='''[gd_scene load_steps=7 format=3]

[ext_resource type="Script" path="res://player.gd" id="1"]
[ext_resource type="Script" path="res://demo.gd" id="2"]
[ext_resource type="SpriteFrames" path="res://assets/demo_frames.tres" id="3"]

[sub_resource type="RectangleShape2D" id="PlayerShape"]
size = Vector2(20, 20)

[sub_resource type="RectangleShape2D" id="WallShape"]
size = Vector2(20, 190)

[sub_resource type="StyleBoxFlat" id="PanelStyle"]
bg_color = Color(0.12, 0.17, 0.24, 1)
corner_radius_top_left = 6
corner_radius_top_right = 6
corner_radius_bottom_left = 6
corner_radius_bottom_right = 6

[node name="Demo" type="Node2D"]
script = ExtResource("2")

[node name="Background" type="ColorRect" parent="."]
offset_right = 480.0
offset_bottom = 300.0
mouse_filter = 2
color = Color(0.07, 0.1, 0.14, 1)

[node name="Player" type="CharacterBody2D" parent="."]
position = Vector2(70, 140)
script = ExtResource("1")

[node name="AnimatedSprite2D" type="AnimatedSprite2D" parent="Player"]
texture_filter = 1
sprite_frames = ExtResource("3")
animation = &"walk"
scale = Vector2(2, 2)

[node name="CollisionShape2D" type="CollisionShape2D" parent="Player"]
shape = SubResource("PlayerShape")

[node name="Wall" type="StaticBody2D" parent="."]
position = Vector2(250, 150)

[node name="CollisionShape2D" type="CollisionShape2D" parent="Wall"]
shape = SubResource("WallShape")

[node name="WallVisual" type="ColorRect" parent="Wall"]
offset_left = -10.0
offset_top = -95.0
offset_right = 10.0
offset_bottom = 95.0
mouse_filter = 2
color = Color(0.36, 0.45, 0.55, 1)

[node name="UI" type="CanvasLayer" parent="."]

[node name="Title" type="Label" parent="UI"]
offset_left = 20.0
offset_top = 12.0
offset_right = 440.0
offset_bottom = 44.0
text = "AI Harness | native nodes"

[node name="Button" type="Button" parent="UI"]
offset_left = 320.0
offset_top = 120.0
offset_right = 450.0
offset_bottom = 164.0
text = "Click me"

[node name="Status" type="Label" parent="UI"]
offset_left = 320.0
offset_top = 175.0
offset_right = 450.0
offset_bottom = 203.0
text = "Ready"

[connection signal="pressed" from="UI/Button" to="." method="_on_button_pressed"]
'''

def main():
    p=argparse.ArgumentParser(); p.add_argument('destination'); a=p.parse_args(); dst=Path(a.destination).expanduser().resolve()
    if dst.exists() or any((parent/'project.godot').exists() for parent in dst.parents): p.error('Destination must be a new directory outside another Godot project')
    try: from PIL import Image, ImageDraw
    except ImportError: p.error('Demo generation requires Pillow; see README')
    dst.mkdir(parents=True,exist_ok=False); (dst/'assets').mkdir(); (dst/'qa').mkdir()
    shutil.copytree(HERE,dst/'tools'/'ai_godot',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    bundle=HERE.parent.parent
    if (bundle/'AGENTS.md').is_file(): shutil.copy2(bundle/'AGENTS.md',dst/'AGENTS.md')
    if (bundle/'docs'/'standards').is_dir(): shutil.copytree(bundle/'docs',dst/'docs')
    for name,content in [('project.godot',PROJECT),('player.gd',PLAYER),('demo.gd',UI),('demo.tscn',SCENE)]: (dst/name).write_text(content,encoding='utf-8')
    sheet=Image.new('RGBA',(256,32),(0,0,0,0)); d=ImageDraw.Draw(sheet)
    for i in range(8):
        x=i*32; offset=[0,1,2,1,0,-1,-2,-1][i]
        d.rectangle((x+10,5,x+21,14),fill=(240,205,150,255)); d.rectangle((x+8,15,x+23,23),fill=(43,184,170,255)); d.rectangle((x+10+offset,24,x+13+offset,28),fill=(180,216,230,255)); d.rectangle((x+18-offset,24,x+21-offset,28),fill=(180,216,230,255))
    sheet.save(dst/'assets'/'demo_sheet.png')
    # Known fixture, static native SpriteFrames serialized solely for initial demo; sprite-build independently tests Godot API generation.
    text='[gd_resource type="SpriteFrames" load_steps=10 format=3]\n\n[ext_resource type="Texture2D" path="res://assets/demo_sheet.png" id="1"]\n'
    for i in range(8): text+=f'\n[sub_resource type="AtlasTexture" id="Atlas_{i}"]\natlas = ExtResource("1")\nregion = Rect2({i*32}, 0, 32, 32)\nfilter_clip = true\n'
    frames=', '.join('{"duration": 1.0, "texture": SubResource("Atlas_%d")}'%i for i in range(8))
    text+='\n[resource]\nanimations = [{"frames": ['+frames+'], "loop": true, "name": &"walk", "speed": 10.0}]\n'
    (dst/'assets'/'demo_frames.tres').write_text(text,encoding='utf-8')
    movement=[{'type':'assert','node':'Player','property':'position','component':'x','op':'approx','value':70}, {'type':'action','name':'ui_right','pressed':True},{'type':'wait','frames':30},{'type':'assert','node':'Player','property':'position','component':'x','op':'gt','value':100},{'type':'wait','frames':120},{'type':'assert','node':'Player','property':'position','component':'x','op':'lte','value':231},{'type':'assert','node':'Player','property':'position','component':'x','op':'gte','value':220},{'type':'action','name':'ui_right','pressed':False},{'type':'wait','frames':4},{'type':'assert','node':'Player','property':'velocity','component':'x','op':'approx','value':0}]
    ui=[{'type':'assert','node':'UI/Status','property':'text','value':'Ready'}, {'type':'click','x':385,'y':142},{'type':'wait','frames':3},{'type':'assert','node':'UI/Status','property':'text','value':'Clicked'},{'type':'screenshot','name':'ui_clicked'}]
    spec={'output':'res://qa/GeneratedPlayer.tscn','root':{'type':'CharacterBody2D','name':'Player','children':[{'type':'AnimatedSprite2D','name':'AnimatedSprite2D','properties':{'sprite_frames':{'type':'resource','value':'res://assets/generated_frames.tres'},'animation':{'type':'StringName','value':'walk'}}},{'type':'CollisionShape2D','name':'CollisionShape2D','properties':{'shape':{'type':'RectangleShape2D','value':[20,20]}}},{'type':'Camera2D','name':'Camera2D'}]}}
    for name,data in [('movement.json',{'scene':'res://demo.tscn','steps':movement}),('ui_visual.json',{'scene':'res://demo.tscn','steps':ui}),('scene_spec.json',spec)]: (dst/'qa'/name).write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(f'Created fixture at {dst}. Godot execution NOT RUN.')
if __name__=='__main__': main()
