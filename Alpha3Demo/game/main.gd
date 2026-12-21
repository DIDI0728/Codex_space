extends Node2D

@onready var fox := $Fox
@onready var sparks := $Sparks.get_children()
@onready var start: Vector2 = fox.position
var collected := 0
var falls := 0
var won := false

func _ready() -> void:
	for i in sparks.size():
		var spark: Area2D = sparks[i]
		spark.body_entered.connect(_pick_up.bind(spark))
		var icon: Sprite2D = spark.get_node("Icon")
		var drift := create_tween().set_loops().set_trans(Tween.TRANS_SINE)
		drift.tween_property(icon, "position:y", -4.0, 0.65 + i * 0.08)
		drift.tween_property(icon, "position:y", 0.0, 0.65 + i * 0.08)
	_refresh()

func _refresh() -> void:
	$HUD/Count.text = "火种   %d / %d" % [collected, sparks.size()]
	$Gate/Light.visible = collected == sparks.size()
	$HUD/Win.visible = won
	$HUD/Hint.text = "穿过鸟居" if collected == sparks.size() else "收集火种，点亮鸟居"

func _on_gate_exited(body: Node2D) -> void:
	if body == fox and not won:
		_refresh()

func _pick_up(body: Node2D, spark: Area2D) -> void:
	if body != fox or not spark.visible or won:
		return
	spark.hide()
	collected += 1
	_refresh()
	$HUD/Icon.scale = Vector2.ONE * 1.4
	create_tween().tween_property($HUD/Icon, "scale", Vector2.ONE, 0.25)

func _physics_process(_delta: float) -> void:
	if Input.is_action_just_pressed(&"restart"):
		won = false
		collected = 0
		falls = 0
		for spark in sparks:
			spark.show()
		fox.reset_at(start)
		_refresh()
		return
	if won:
		return
	if fox.position.y > get_viewport_rect().size.y:
		falls += 1
		fox.reset_at(start)
		return
	if $Gate.overlaps_body(fox) and fox.is_on_floor():
		if collected == sparks.size():
			won = true
			fox.finish()
			_refresh()
			$HUD/Hint.text = "渡火成功"
		else:
			$HUD/Hint.text = "还差 %d 枚火种" % (sparks.size() - collected)
