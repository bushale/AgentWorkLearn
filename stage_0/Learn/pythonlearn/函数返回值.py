def return_name(first_name, last_name):
    full_name = f"{first_name} {last_name}"
    return full_name.title()
name = return_name('张', '三')
print(name)