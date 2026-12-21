extends CenterContainer

@onready var resume: Button = %Resume

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		if visible:
			_resume()
		elif not get_tree().paused:
			get_tree().paused = true
			show()
			resume.grab_focus()

func _resume() -> void:
	resume.release_focus()
	hide()
	get_tree().paused = false

func _exit_tree() -> void:
	if visible:
		get_tree().paused = false
