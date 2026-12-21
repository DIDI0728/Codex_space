# Godot 4.x, explicit one-shot local automation. No listeners or arbitrary code evaluation.
extends SceneTree

const ALLOWED_NODES = ["Node", "Node2D", "CharacterBody2D", "StaticBody2D", "RigidBody2D", "Area2D", "CollisionShape2D", "Sprite2D", "AnimatedSprite2D", "Camera2D", "Timer", "AnimationPlayer", "CanvasLayer", "Control", "PanelContainer", "MarginContainer", "VBoxContainer", "HBoxContainer", "GridContainer", "ScrollContainer", "CenterContainer", "Label", "Button", "TextureButton", "TextureRect", "ProgressBar", "TextureProgressBar", "ColorRect", "AudioStreamPlayer", "AudioStreamPlayer2D", "GPUParticles2D", "NavigationAgent2D"]
var request: Dictionary = {}
var failure: String = ""
var node_count: int = 0

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args = OS.get_cmdline_user_args()
	if args.size() != 1:
		push_error("Expected request JSON after --")
		quit(2)
		return
	var file = FileAccess.open(args[0], FileAccess.READ)
	if file == null:
		push_error("Cannot open request")
		quit(2)
		return
	var parsed = JSON.parse_string(file.get_as_text())
	file.close()
	if not parsed is Dictionary:
		push_error("Invalid JSON request")
		quit(2)
		return
	request = parsed
	var result: Dictionary = {}
	match request.get("operation", ""):
		"sprite_build": result = _sprite_build()
		"scene_build": result = _scene_build()
		"inspect": result = _inspect()
		"play_test": result = await _play_test()
		_: result = _fail("Unknown operation")
	result["godot_version"] = Engine.get_version_info().get("string", "unknown")
	result["operation"] = request.get("operation")
	if request.get("graphical", false):
		var window := DisplayServer.window_get_size()
		result["window_size"] = [window.x, window.y]
		result["viewport_transform"] = str(root.get_final_transform())
		result["user_dir"] = ProjectSettings.globalize_path("user://")
	var report = FileAccess.open(str(request.get("report", "")), FileAccess.WRITE)
	if report == null:
		push_error("Cannot write report")
		quit(2)
		return
	report.store_string(JSON.stringify(result, "\t"))
	report.close()
	quit(0 if result.get("status") == "PASS" else 1)

func _fail(message: String) -> Dictionary:
	return {"status": "FAIL", "reason": message}

func _is_resource_path(path: String, suffix: String = "") -> bool:
	return path.begins_with("res://") and not path.contains("..") and not path.contains("\\") and (suffix.is_empty() or path.ends_with(suffix))

func _sprite_build() -> Dictionary:
	var image_path = str(request.get("image", ""))
	var output = str(request.get("output", ""))
	if not _is_resource_path(image_path) or not _is_resource_path(output, ".tres") or FileAccess.file_exists(output):
		return _fail("Invalid path or output already exists")
	var tex = ResourceLoader.load(image_path) as Texture2D
	if tex == null:
		return _fail("Texture could not be loaded; import project first")
	var rows = int(request.get("rows", 0))
	var cols = int(request.get("cols", 0))
	if rows <= 0 or cols <= 0 or rows * cols > 4096 or tex.get_width() % cols != 0 or tex.get_height() % rows != 0:
		return _fail("Texture grid invalid")
	var cw = float(tex.get_width()) / cols
	var ch = float(tex.get_height()) / rows
	if cw != float(request.get("cell_width", 0)) or ch != float(request.get("cell_height", 0)):
		return _fail("Imported texture dimensions differ from reviewed source")
	var sprite_frames = SpriteFrames.new()
	sprite_frames.remove_animation(&"default")
	var summary: Array = []
	for animation in request.get("animations", []):
		var name = StringName(str(animation.get("name", "")))
		if str(name).is_empty() or sprite_frames.has_animation(name):
			return _fail("Empty or duplicate animation name")
		var speed = float(animation.get("fps", 0))
		if speed <= 0.0 or speed > 240.0:
			return _fail("Invalid animation FPS")
		sprite_frames.add_animation(name)
		sprite_frames.set_animation_speed(name, speed)
		sprite_frames.set_animation_loop(name, bool(animation.get("loop", true)))
		for frame in animation.get("frames", []):
			var index = int(frame)
			if index < 0 or index >= rows * cols:
				return _fail("Frame outside grid")
			var tile = AtlasTexture.new()
			tile.atlas = tex
			tile.region = Rect2(float(index % cols) * cw, floor(float(index) / cols) * ch, cw, ch)
			tile.filter_clip = true
			sprite_frames.add_frame(name, tile)
		if sprite_frames.get_frame_count(name) == 0:
			return _fail("Empty animation")
		summary.append({"name": str(name), "frames": sprite_frames.get_frame_count(name), "fps": speed, "loop": sprite_frames.get_animation_loop(name)})
	if summary.is_empty():
		return _fail("No animations")
	var err = ResourceSaver.save(sprite_frames, output)
	if err != OK:
		return _fail("ResourceSaver error: %s" % err)
	var loaded = ResourceLoader.load(output, "SpriteFrames", ResourceLoader.CACHE_MODE_IGNORE) as SpriteFrames
	if loaded == null:
		return _fail("Saved resource could not be reloaded")
	for a in range(summary.size()):
		var item = summary[a]
		var name = StringName(item["name"])
		if not loaded.has_animation(name) or loaded.get_frame_count(name) != item["frames"] or not is_equal_approx(loaded.get_animation_speed(name), item["fps"]) or loaded.get_animation_loop(name) != item["loop"]:
			return _fail("Saved animation verification failed")
		var indices = request["animations"][a]["frames"]
		for i in range(indices.size()):
			var index = int(indices[i])
			var tile = loaded.get_frame_texture(name, i) as AtlasTexture
			var region = Rect2((index % cols) * cw, floor(float(index) / cols) * ch, cw, ch)
			if tile == null or tile.atlas == null or tile.atlas.resource_path != image_path or tile.region != region or not tile.filter_clip:
				return _fail("Reloaded atlas mismatch at %s frame %d" % [name, i])
		item["regions_verified"] = indices.size()
	return {"status": "PASS", "resource": output, "animations": summary, "visual_playback": "NOT RUN", "note": "Native resource saved/reloaded; not animation quality acceptance."}

func _has_property(object: Object, key: String) -> bool:
	for item in object.get_property_list():
		if str(item.get("name")) == key:
			return true
	return false

func _value(value: Variant) -> Variant:
	if not value is Dictionary:
		return value
	var kind = str(value.get("type", ""))
	var v = value.get("value")
	match kind:
		"Vector2": return Vector2(float(v[0]), float(v[1]))
		"Vector2i": return Vector2i(int(v[0]), int(v[1]))
		"Color": return Color(float(v[0]), float(v[1]), float(v[2]), float(v[3]))
		"StringName": return StringName(str(v))
		"NodePath": return NodePath(str(v))
		"int": return int(v)
		"resource":
			if _is_resource_path(str(v)) and ResourceLoader.exists(str(v)):
				return ResourceLoader.load(str(v))
		"RectangleShape2D":
			var shape = RectangleShape2D.new()
			shape.size = Vector2(float(v[0]), float(v[1]))
			return shape
		"CircleShape2D":
			var circle = CircleShape2D.new()
			circle.radius = float(v)
			return circle
	failure = "Unsupported value descriptor: %s" % kind
	return null

func _build_node(spec: Dictionary, parent: Node = null, owner_node: Node = null) -> Node:
	node_count += 1
	if node_count > 500:
		failure = "Scene size exceeds 500 nodes"
		return null
	var kind = str(spec.get("type", ""))
	var label = str(spec.get("name", ""))
	if not (kind in ALLOWED_NODES) or not label.is_valid_identifier():
		failure = "Unsupported node type or name: %s / %s" % [kind, label]
		return null
	if parent != null and parent.has_node(NodePath(label)):
		failure = "Duplicate sibling name: %s" % label
		return null
	var node = ClassDB.instantiate(StringName(kind)) as Node
	if node == null:
		failure = "Could not instantiate %s" % kind
		return null
	node.name = label
	if parent != null:
		parent.add_child(node)
		node.owner = owner_node
	else:
		owner_node = node
	for key in spec.get("properties", {}):
		if str(key) in ["owner", "name", "script", "scene_file_path", "process_mode"] or not _has_property(node, str(key)):
			failure = "Unsupported property: %s.%s" % [label, key]
			break
		var value = _value(spec["properties"][key])
		if not failure.is_empty():
			break
		node.set(key, value)
		if node.get(key) != value:
			failure = "Property did not round-trip: %s.%s" % [label, key]
			break
	if failure.is_empty():
		for child in spec.get("children", []):
			_build_node(child, node, owner_node)
			if not failure.is_empty():
				break
	return node

func _scene_build() -> Dictionary:
	var output = str(request.get("output", ""))
	if not _is_resource_path(output, ".tscn") or FileAccess.file_exists(output):
		return _fail("Invalid path or output already exists")
	var node = _build_node(request.get("root", {}))
	if node == null or not failure.is_empty():
		if node != null:
			node.free()
		return _fail(failure)
	var packed = PackedScene.new()
	var packed_error = packed.pack(node)
	node.free()
	if packed_error != OK:
		return _fail("PackedScene.pack failed: %s" % packed_error)
	var saved = ResourceSaver.save(packed, output)
	if saved != OK:
		return _fail("ResourceSaver failed: %s" % saved)
	var loaded = ResourceLoader.load(output, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
	if loaded == null or loaded.get_state().get_node_count() != node_count:
		return _fail("Saved scene could not be reloaded or node count differs")
	return {"status": "PASS", "scene": output, "saved_node_count": node_count, "runtime": "NOT RUN", "note": "Only new static scene skeleton; scripts/signals are configured separately."}

func _inspect() -> Dictionary:
	var scene = str(request.get("scene", ""))
	if not _is_resource_path(scene):
		return _fail("Invalid scene path")
	var packed = ResourceLoader.load(scene) as PackedScene
	if packed == null:
		return _fail("PackedScene could not load")
	var state = packed.get_state()
	var nodes: Array = []
	for i in range(state.get_node_count()):
		var props: Array = []
		for j in range(state.get_node_property_count(i)):
			props.append(str(state.get_node_property_name(i, j)))
		nodes.append({"path": str(state.get_node_path(i)), "type": str(state.get_node_type(i)), "properties": props})
	return {"status": "PASS", "scene": scene, "nodes": nodes, "dependencies": Array(ResourceLoader.get_dependencies(scene)), "connection_count": state.get_connection_count(), "note": "Serialized scene state only; inherited/instantiated children not expanded; no runtime claims."}

func _plain(value: Variant) -> Variant:
	if value is Vector2 or value is Vector2i:
		return [value.x, value.y]
	if value is Color:
		return [value.r, value.g, value.b, value.a]
	if value is StringName or value is NodePath:
		return str(value)
	if value == null or value is String or value is bool or value is int or value is float:
		return value
	return str(value)

func _assert_step(target: Node, step: Dictionary) -> Dictionary:
	var path = str(step.get("node", "."))
	if path.begins_with("/") or path.contains(".."):
		return _fail("Node path must remain under tested scene")
	var node = target.get_node_or_null(NodePath(path))
	var key = str(step.get("property", ""))
	if node == null or not _has_property(node, key):
		return _fail("Assertion node/property not found: %s.%s" % [path, key])
	var raw = node.get(key)
	if raw is Vector2 or raw is Vector2i:
		if step.get("component") == "x": raw = raw.x
		elif step.get("component") == "y": raw = raw.y
	var actual = _plain(raw)
	var expected = step.get("value")
	var op = str(step.get("op", "eq"))
	var ok = false
	match op:
		"eq": ok = actual == expected
		"ne": ok = actual != expected
		"gt", "gte", "lt", "lte", "approx":
			if not (actual is float or actual is int) or not (expected is float or expected is int):
				return _fail("Numeric comparison requires numeric values")
			match op:
				"gt": ok = actual > expected
				"gte": ok = actual >= expected
				"lt": ok = actual < expected
				"lte": ok = actual <= expected
				"approx": ok = absf(float(actual) - float(expected)) <= float(step.get("tolerance", 0.01))
		_: return _fail("Unsupported assertion operator")
	return {"status": "PASS" if ok else "FAIL", "node": path, "property": key, "op": op, "actual": actual, "expected": expected}

func _trace(target: Node, step: Dictionary) -> Dictionary:
	var path := str(step.get("node", ""))
	var label := str(step.get("name", ""))
	var count := int(step.get("frames", 0))
	if path.begins_with("/") or path.contains("..") or not label.is_valid_identifier() or count < 1 or count > 60:
		return _fail("Invalid trace")
	var sprite := target.get_node_or_null(NodePath(path)) as AnimatedSprite2D
	var samples := []
	for i in range(count):
		await RenderingServer.frame_post_draw
		if not is_instance_valid(sprite) or not sprite.is_inside_tree():
			return _fail("Trace needs a live AnimatedSprite2D")
		var image := root.get_texture().get_image()
		var file := "%s_%03d.png" % [label, i]
		var output := str(request.artifact_dir).path_join(file)
		if not image or image.is_empty() or FileAccess.file_exists(output) or image.save_png(output) != OK:
			return _fail("Capture failed: " + file)
		samples.append({"file":file, "draw":Engine.get_frames_drawn(), "physics":Engine.get_physics_frames(),
			"animation":str(sprite.animation), "frame":sprite.frame, "paused":paused,
			"position":_plain(sprite.global_position), "size":_plain(image.get_size())})
	return {"status":"PASS", "samples":samples, "node":path, "visual_review":"NOT RUN"}

func _play_test() -> Dictionary:
	var path = str(request.get("scene", ""))
	if not _is_resource_path(path):
		return _fail("Invalid test scene")
	var packed = ResourceLoader.load(path) as PackedScene
	if packed == null:
		return _fail("Test scene did not load")
	var target = packed.instantiate()
	if target == null:
		return _fail("Test scene failed to instantiate")
	root.add_child(target)
	current_scene = target
	await process_frame
	var results: Array = []
	var passed = true
	var actions: Array[StringName] = []
	var held_keys := {}
	var assertion_count = 0
	for step in request.get("steps", []):
		var result: Dictionary = {"status": "PASS"}
		var kind = str(step.get("type", ""))
		match kind:
			"wait":
				var count = int(step.get("frames", 1))
				if count < 1 or count > 600:
					result = _fail("Wait must be 1–600 physics frames")
				else:
					for i in range(count):
						await physics_frame
					await process_frame
			"action":
				var action = StringName(str(step.get("name", "")))
				var pressed = bool(step.get("pressed", true))
				if not InputMap.has_action(action):
					result = _fail("Unknown InputMap action: %s" % action)
				else:
					var event = InputEventAction.new()
					event.action = action
					event.pressed = pressed
					event.strength = 1.0 if pressed else 0.0
					Input.parse_input_event(event)
					if pressed and not actions.has(action): actions.append(action)
					elif not pressed: actions.erase(action)
					await process_frame
			"key":
				var code = OS.find_keycode_from_string(str(step.get("name", "")))
				if code == KEY_NONE or typeof(step.get("pressed")) != TYPE_BOOL:
					result = _fail("Key needs a valid key name and boolean pressed")
				else:
					var key_event = InputEventKey.new()
					key_event.keycode = code
					key_event.physical_keycode = code
					key_event.pressed = step["pressed"]
					Input.parse_input_event(key_event)
					if key_event.pressed: held_keys[code] = key_event
					else: held_keys.erase(code)
					await process_frame
			"trace":
				result = await _trace(target, step)
			"click":
				var pos = Vector2(float(step.get("x", 0)), float(step.get("y", 0)))
				var motion = InputEventMouseMotion.new()
				motion.position = pos
				motion.global_position = pos
				root.push_input(motion, true)
				for pressed in [true, false]:
					var click = InputEventMouseButton.new()
					click.position = pos
					click.global_position = pos
					click.button_index = MOUSE_BUTTON_LEFT
					click.pressed = pressed
					click.button_mask = MOUSE_BUTTON_MASK_LEFT if pressed else 0
					root.push_input(click, true)
					await process_frame
			"assert":
				assertion_count += 1
				result = _assert_step(target, step)
			"screenshot":
				var name = str(step.get("name", "capture"))
				if DisplayServer.get_name() == "headless" or not bool(request.get("graphical", false)):
					result = _fail("Graphical screenshot not available")
				elif not name.is_valid_identifier():
					result = _fail("Invalid screenshot name")
				else:
					await RenderingServer.frame_post_draw
					var texture = root.get_texture()
					var image = texture.get_image() if texture != null else null
					if image == null or image.is_empty():
						result = _fail("No rendered image")
					else:
						var output = str(request.get("artifact_dir")) + "/" + name + ".png"
						if FileAccess.file_exists(output) or image.save_png(output) != OK:
							result = _fail("Screenshot could not be saved")
						else:
							result["file"] = output
							result["visual_review"] = "NOT RUN"
			_: result = _fail("Unsupported test step: %s" % kind)
		result["type"] = kind
		results.append(result)
		if result.get("status") != "PASS":
			passed = false
			break
	for action in actions:
		Input.action_release(action)
	for key in held_keys.values():
		var release: InputEventKey = key.duplicate()
		release.pressed = false
		Input.parse_input_event(release)
	current_scene = null
	target.queue_free()
	await process_frame
	return {"status": "PASS" if passed and assertion_count > 0 else "FAIL", "scene": path, "steps": results, "assertions_executed": assertion_count, "visual_review": "NOT RUN", "note": "Isolated scene test; not equivalent to production entry, target device or human playtest. Unexecuted steps after failure are not passed."}
