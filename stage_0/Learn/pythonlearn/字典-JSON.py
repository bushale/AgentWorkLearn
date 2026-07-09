import json

person = {
    "name": "张三",
    "age": 30,
    "city": "北京"
}

json_str = json.dumps(person)
print(json_str)

with open("person.json", "w", encoding="utf-8") as f:
    json.dump(person, f)
with open("person.json", "r", encoding="utf-8") as f:
    person_dict = json.load(f)
    print(person_dict)
person_dict = json.loads(json_str)
print(person_dict)