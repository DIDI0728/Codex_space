@tool
extends EditorPlugin

var scene_id := 0
var base_hash := ""
var folder := ""
var seq := 0
var plan: Dictionary
var edit: Dictionary
var identity: Dictionary
var original_root: Node
var history: UndoRedo
var edited_version := -1
var original := ""
var pending := false
var saved := false
var test_play := false
var last_poll := 0
var dispatching := false

func _enter_tree() -> void:
	set_process(false)
	var session := OS.get_environment("SAFE_SESSION")
	if session.is_empty():
		_legacy_enter()
		return
	if session.length() != 32 or not session.is_valid_hex_number():
		return
	folder = OS.get_environment("SAFE_FOLDER") + "/"
	var expected := OS.get_environment("SAFE_HASH")
	if expected != FileAccess.get_sha256(folder + "plan.json"):
		return
	plan = JSON.parse_string(FileAccess.get_file_as_string(folder + "plan.json"))
	edit = plan.edit
	identity = {"schema":2, "session":session, "transaction":plan.transaction,
		"scene":edit.scene, "pid":OS.get_process_id(), "plan":expected}
	set_process(true)

func _write(path: String, reply: Dictionary) -> void:
	var file := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if not file:
		push_error("Cannot open reply")
		return
	file.store_string(JSON.stringify(reply, "\t"))
	file.close()
	if DirAccess.rename_absolute(path + ".tmp", path) != OK:
		push_error("Cannot commit reply")

func _busy() -> bool:
	var fs := EditorInterface.get_resource_filesystem()
	return fs.is_scanning() or fs.is_importing()

func _state(root: Node) -> Dictionary:
	return {"dirty":Array(EditorInterface.get_unsaved_scenes()),
		"playing":EditorInterface.is_playing_scene(), "busy":_busy(),
		"root":root.scene_file_path, "root_id":str(root.get_instance_id()),
		"hash":FileAccess.get_sha256(edit.scene)}

func _cancel(root: Node) -> void:
	if test_play:
		EditorInterface.stop_playing_scene()
		test_play = false
		return
	if pending and history and history.get_version() == edited_version and root == original_root:
		history.undo()
		pending = false
	var state := _state(root)
	if state.dirty.is_empty() and not state.playing and not state.busy:
		_write(folder + "closed.json", state)
		set_process(false)
		get_tree().quit()
	elif not state.dirty.is_empty():
		_write(folder + "preserve.json", state)
		set_process(false)

func _process(_delta: float) -> void:
	if dispatching:
		return
	dispatching = true
	_poll(_delta)
	dispatching = false

func _poll(_delta: float) -> void:
	if identity.is_empty():
		_legacy_process(_delta)
		return
	if Time.get_ticks_msec() - last_poll < 70:
		return
	last_poll = Time.get_ticks_msec()
	var root := EditorInterface.get_edited_scene_root()
	if not root or root.scene_file_path.is_empty() or _busy():
		return
	if FileAccess.file_exists(folder + "cancel"):
		_cancel(root)
		return
	var prefix := folder + str(seq)
	if not FileAccess.file_exists(prefix + ".request") or FileAccess.file_exists(prefix + ".held"):
		return
	var request = JSON.parse_string(FileAccess.get_file_as_string(prefix + ".request"))
	var error := ""
	if not request is Dictionary or request.get("seq") != seq:
		error = "sequence"
	else:
		for key in identity:
			if request.get(key) != identity[key]:
				error = "wrong_" + key
	if identity.plan != FileAccess.get_sha256(folder + "plan.json"):
		error = "changed_plan"
	if root.scene_file_path != edit.scene:
		error = "wrong_root"
	var op: String = request.op if error.is_empty() else "invalid"
	var reply := _dispatch(root, op) if error.is_empty() else {"error":error}
	reply.merge(identity)
	reply.seq = seq
	reply.op = op
	reply.ok = not reply.has("error")
	reply.state = _state(root)
	seq += 1
	if op == "save" and OS.get_environment("SAFE_FAULT") in ["before_save","after_save"]:
		_write(prefix + ".held", reply)
		return
	_write(prefix + ".reply", reply)
	if op == "close" and reply.ok:
		set_process(false)
		get_tree().quit()

func _snapshot(root: Node) -> Dictionary:
	var nodes := {}
	_collect(root, root, nodes)
	var resources := {}
	var paths := [edit.scene]
	if edit.has("instance"):
		paths.append(edit.instance)
	while not paths.is_empty():
		var path: String = paths.pop_back()
		if resources.has(path):
			continue
		var uid := ResourceLoader.get_resource_uid(path)
		var deps := ResourceLoader.get_dependencies(path)
		resources[path] = {"uid":ResourceUID.id_to_text(uid),
			"registered":ResourceUID.get_id_path(uid) if ResourceUID.has_id(uid) else "",
			"dependencies":Array(deps)}
		for dep in deps:
			var child := dep.get_slice("::", dep.get_slice_count("::") - 1)
			if child.begins_with("res://"):
				paths.append(child)
	return {"nodes":nodes, "resources":resources, "renderer":DisplayServer.get_name(),
		"project":ProjectSettings.get_setting("application/config/name"),
		"profile":ProjectSettings.globalize_path("user://")}

func _guard(root: Node, saving: bool) -> String:
	var state := _state(root)
	if root != original_root or state.root != edit.scene or state.busy:
		return "unstable"
	if state.playing:
		return "playing"
	if state.dirty != ([edit.scene] if saving else []):
		return "dirty"
	if state.hash != edit.before or (edit.has("instance") and FileAccess.get_sha256(edit.instance) != edit.source):
		return "stale"
	if FileAccess.file_exists(folder + "cancel") or identity.plan != FileAccess.get_sha256(folder + "plan.json"):
		return "cancelled"
	return ""

func _dispatch(root: Node, op: String) -> Dictionary:
	if op == "close":
		if EditorInterface.is_playing_scene() or not EditorInterface.get_unsaved_scenes().is_empty():
			return {"error":"busy"}
		return {}
	if seq == 0 and op == "inspect":
		original_root = root
		return _snapshot(root)
	if OS.get_environment("SAFE_MODE") != "preview" or saved:
		return {"error":"write_disabled"}
	if seq == 1 and op == "inject_play" and OS.get_environment("SAFE_FAULT") == "playing":
		test_play = true
		EditorInterface.play_main_scene()
		return {"started":true}
	if seq == 1 and op == "inject_dirty" and OS.get_environment("SAFE_FAULT") == "dirty":
		return _change(root, true)
	if op == "apply" and (seq == 1 or (seq == 2 and OS.get_environment("SAFE_FAULT") in ["dirty","playing"])):
		return _change(root, false)
	if op == "save" and seq == 2 and pending:
		var reason := _guard(root, true)
		if not reason.is_empty() or history.get_version() != edited_version:
			return {"error":"save_conflict"}
		_write(folder + "before_save.json", _state(root))
		if OS.get_environment("SAFE_FAULT") == "before_save":
			return {"error":"held"}
		if not _guard(root, true).is_empty():
			return {"error":"last_check"}
		# Saving can pump another editor frame. _process must not consume this request twice.
		var err := EditorInterface.save_scene()
		if err != OK:
			return {"error":"save", "code":err}
		saved = true
		pending = false
		return {"save_error":err, "snapshot":_snapshot(root)}
	return {"error":"phase"}

func _change(root: Node, inject: bool) -> Dictionary:
	var reason := _guard(root, false)
	if not reason.is_empty():
		return {"error":reason}
	var label := root.get_node_or_null(NodePath(edit.label)) as Label
	if not label or label.owner != root or label.text != edit.get("original",label.text):
		return {"error":"label"}
	var manager := get_undo_redo()
	history = manager.get_history_undo_redo(manager.get_object_history_id(root))
	if not history:
		return {"error":"history"}
	var parent: Node
	var child: Node
	if edit.has("instance"):
		parent = root.get_node_or_null(NodePath(edit.parent))
		if not parent or (parent != root and parent.owner != root) or parent.has_node(NodePath(edit.name)):
			return {"error":"conflict"}
		var packed := load(edit.instance) as PackedScene
		if not packed or not packed.can_instantiate():
			return {"error":"instance"}
		child = packed.instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
		child.name = edit.name
	if not _guard(root, false).is_empty():
		if child:
			child.free()
		return {"error":"preflight"}
	var version := history.get_version()
	original = label.text
	manager.create_action("Fixture unsaved edit" if inject else "Approved preview", UndoRedo.MERGE_DISABLE, root)
	if child:
		manager.add_do_method(parent, "add_child", child)
		manager.add_do_property(child, "owner", root)
		manager.add_do_reference(child)
		manager.add_undo_method(parent, "remove_child", child)
	manager.add_do_property(label, "text", "Fixture dirty" if inject else edit.text)
	manager.add_undo_property(label, "text", original)
	manager.commit_action()
	edited_version = history.get_version()
	pending = true
	if inject:
		return {"unsaved_text":label.text}
	if version == edited_version or label.text != edit.text or (child and child.owner != root):
		return {"error":"commit"}
	if not history.undo() or history.get_version() != version or label.text != original or (child and child.get_parent()):
		return {"error":"undo"}
	if not history.redo() or history.get_version() != edited_version or label.text != edit.text or label.owner != root:
		return {"error":"redo"}
	if child and (child.get_parent() != parent or child.owner != root or child.scene_file_path != edit.instance):
		return {"error":"binding"}
	return {"undo":true, "redo":true, "versions":[version,edited_version], "original":original,
		"text":label.text, "owner":str(root.get_path_to(label.owner))}

func _legacy_enter() -> void:
	set_process(false)
	var session := OS.get_environment("AI_LIVE_SESSION")
	if session.length() != 32 or not session.is_valid_hex_number():
		return
	folder = "res://.ai_godot/runs/live_" + session + "/"
	if DirAccess.dir_exists_absolute(folder) and not FileAccess.file_exists(folder + "0.reply"):
		set_process(true)

func _legacy_process(_delta: float) -> void:
	if Time.get_ticks_msec() - last_poll < 80:
		return
	last_poll = Time.get_ticks_msec()
	var root := EditorInterface.get_edited_scene_root()
	if root == null or root.scene_file_path.is_empty() or EditorInterface.get_resource_filesystem().is_scanning():
		return
	var prefix := folder + str(seq)
	if not FileAccess.file_exists(prefix + ".request"):
		return
	var op := FileAccess.get_file_as_string(prefix + ".request")
	seq += 1
	var reply := _legacy_dispatch(root, op)
	reply["seq"] = seq - 1
	reply["pid"] = OS.get_process_id()
	reply["scene"] = root.scene_file_path
	reply["dirty"] = Array(EditorInterface.get_unsaved_scenes())
	var f := FileAccess.open(prefix + ".tmp", FileAccess.WRITE)
	if not f:
		push_error("Live reply unavailable")
		set_process(false)
		return
	f.store_string(JSON.stringify(reply, "\t"))
	f.close()
	if DirAccess.rename_absolute(prefix + ".tmp", prefix + ".reply") != OK:
		push_error("Cannot commit live reply")
		set_process(false)
		return
	if op == "close" and reply.ok:
		set_process(false)
		get_tree().quit()

func _legacy_dispatch(root: Node, op: String) -> Dictionary:
	match op:
		"inspect":
			if scene_id == 0:
				scene_id = root.get_instance_id()
				base_hash = FileAccess.get_sha256(root.scene_file_path)
			var nodes := {}
			_collect(root, root, nodes)
			return {"ok":true, "protocol":1, "version":Engine.get_version_info().string,
				"project":ProjectSettings.get_setting("application/config/name"),
				"renderer":DisplayServer.get_name(), "nodes":nodes, "hash":FileAccess.get_sha256(root.scene_file_path)}
		"apply":
			return {"ok":false,"error":"write_disabled"}
		"close":
			if not EditorInterface.get_unsaved_scenes().is_empty() or EditorInterface.is_playing_scene():
				return {"ok":false,"error":"busy"}
			return {"ok":true}
		_:
			return {"ok":false,"error":"unsupported"}

func _collect(root: Node, node: Node, nodes: Dictionary) -> void:
	var item := {"type":node.get_class(), "source":node.scene_file_path,
		"owner":str(root.get_path_to(node.owner)) if node.owner else ""}
	if node is Node2D:
		item.position = [node.position.x, node.position.y]
	if node is Label or node is Button:
		item.text = node.text
	if node is AnimatedSprite2D and node.sprite_frames:
		item.frames = node.sprite_frames.resource_path
		item.animations = Array(node.sprite_frames.get_animation_names())
	if node is Control and node.theme:
		item.theme = node.theme.resource_path
	if node is Button:
		item.pressed = []
		for connection in node.pressed.get_connections():
			if connection.flags & CONNECT_PERSIST:
				item.pressed.append(str(connection.callable.get_method()))
	nodes[str(root.get_path_to(node))] = item
	for child in node.get_children():
		_collect(root, child, nodes)

