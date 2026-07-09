def greet_user(ID,name='Jack'):
    """Display a simple greeting."""
    print(f"Hello!,序号是{ID}的{name}")
greet_user("爱丽丝")
greet_user(ID=1)
greet_user(name="Bob",ID=2)