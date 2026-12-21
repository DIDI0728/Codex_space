extends CharacterBody2D

@export var speed: float = 120.0
@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

func _physics_process(_delta: float) -> void:
	velocity = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down") * speed
	move_and_slide()
	if velocity.length() > 0.0:
		sprite.play(&"walk")
	else:
		sprite.stop()
