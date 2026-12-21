@tool
extends EditorPlugin

# No polling outside an explicitly launched, disposable editor session.
var folder := ""
var seq := 0
var base_hash := ""
var scene_id := 0
var last_poll := 0

func _enter_tree() -> void:
	set_process(false)
	var session := OS.get_environment("AI_LIVE_SESSION")
	if session.length() != 32 or not session.is_valid_hex_number():
		return
	folder = "res://.ai_godot/runs/live_" + session + "/"
	if DirAccess.dir_exists_absolute(folder) and not FileAccess.file_exists(folder + "0.reply"):
		set_process(true)

func _process(_delta: float) -> void:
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
	var reply := _dispatch(root, op)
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

func _dispatch(root: Node, op: String) -> Dictionary:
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
			if FileAccess.file_exists(folder + "cancel"):
				return {"ok":false,"error":"cancelled"}
			if root.get_instance_id() != scene_id or not EditorInterface.get_unsaved_scenes().is_empty():
				return {"ok":false,"error":"dirty_or_changed"}
			var path := folder + "plan.json"
			var expected := OS.get_environment("AI_LIVE_PLAN")
			if expected.is_empty() or expected != FileAccess.get_sha256(path):
				return {"ok":false,"error":"write_disabled"}
			var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
			if plan.scene != root.scene_file_path or plan.before != base_hash or not _unchanged(root, plan):
				return {"ok":false,"error":"stale"}
			return _place(root, plan)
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

func _unchanged(root: Node, plan: Dictionary) -> bool:
	return (root == EditorInterface.get_edited_scene_root()
		and FileAccess.get_sha256(plan.scene) == plan.before
		and FileAccess.get_sha256(plan.instance) == plan.source)

func _place(root: Node, plan: Dictionary) -> Dictionary:
	var parent := root.get_node_or_null(NodePath(plan.parent))
	var label := root.get_node_or_null(NodePath(plan.label)) as Label
	if not parent or not label or (parent != root and parent.owner != root) or label.owner != root:
		return {"ok":false,"error":"target"}
	if parent.has_node(NodePath(plan.name)) or EditorInterface.is_playing_scene():
		return {"ok":false,"error":"conflict"}
	var packed := load(plan.instance) as PackedScene
	if not packed or not packed.can_instantiate():
		return {"ok":false,"error":"instance"}
	var child := packed.instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
	child.name = plan.name
	var original := label.text
	var manager := get_undo_redo()
	var history := manager.get_history_undo_redo(manager.get_object_history_id(root))
	if not history or not EditorInterface.get_unsaved_scenes().is_empty() or not _unchanged(root, plan):
		child.free()
		return {"ok":false,"error":"preflight"}
	var version := history.get_version()
	manager.create_action("Place HUD instance", UndoRedo.MERGE_DISABLE, root)
	manager.add_do_method(parent, "add_child", child)
	manager.add_do_property(child, "owner", root)
	manager.add_do_property(label, "text", plan.text)
	manager.add_do_reference(child)
	manager.add_undo_property(label, "text", original)
	manager.add_undo_method(parent, "remove_child", child)
	manager.commit_action()
	var edited := history.get_version()
	if edited == version or child.owner != root or label.text != plan.text:
		return {"ok":false,"error":"commit"}
	if not history.undo() or child.get_parent() != null or label.text != original or history.get_version() != version:
		return {"ok":false,"error":"undo"}
	if not history.redo() or child.get_parent() != parent or child.owner != root or label.text != plan.text:
		return {"ok":false,"error":"redo"}
	var dirty := EditorInterface.get_unsaved_scenes()
	if dirty.size() != 1 or dirty[0] != plan.scene or history.get_version() != edited or not _unchanged(root, plan) or FileAccess.file_exists(folder + "cancel"):
		return {"ok":false,"error":"concurrent_change","pending":Array(dirty)}
	var err := EditorInterface.save_scene()
	return {"ok":err == OK, "save_error":err, "undo":true, "redo":true,
		"versions":[version,edited], "after":FileAccess.get_sha256(plan.scene)}
