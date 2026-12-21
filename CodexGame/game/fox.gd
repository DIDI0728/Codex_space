extends CharacterBody2D

@export_range(80, 220) var speed := 150.0
@export_range(200, 400) var jump_velocity := 320.0
@export_range(500, 1200) var gravity := 840.0

@onready var sprite: AnimatedSprite2D = $Sprite
var grace := 0.0
var buffered := 0.0
var locked := false

func reset_at(point: Vector2) -> void:
	global_position = point
	velocity = Vector2.ZERO
	locked = false
	grace = 0.0
	buffered = 0.0
	sprite.flip_h = false
	sprite.play(&"idle")

func _physics_process(delta: float) -> void:
	if locked:
		return
	grace = 0.08 if is_on_floor() else maxf(0.0, grace - delta)
	buffered = 0.10 if Input.is_action_just_pressed(&"jump") else maxf(0.0, buffered - delta)
	velocity.x = Input.get_axis(&"left", &"right") * speed
	if velocity.x != 0:
		sprite.flip_h = velocity.x < 0
	velocity.y += gravity * delta
	if buffered > 0.0 and grace > 0.0:
		velocity.y = -jump_velocity
		grace = 0.0
		buffered = 0.0
	move_and_slide()
	if not is_on_floor():
		sprite.play(&"rise" if velocity.y < 0 else &"fall")
	else:
		sprite.play(&"run" if velocity.x != 0 else &"idle")

func finish() -> void:
	locked = true
	velocity = Vector2.ZERO
	sprite.play(&"idle")
