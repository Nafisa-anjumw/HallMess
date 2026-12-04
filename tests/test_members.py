import pytest
from app.errors import Invalid, NotFound

def test_add_and_get(ctx):
    mid = ctx.members.add(" Rafi ", "B-204", "01712345678")
    assert ctx.members.get(mid)["name"] == "Rafi"

@pytest.mark.parametrize("name,room,phone", [("", "1", "01712345678"), ("A", " ", "01712345678"), ("A", "1", "123"), ("A", "1", "0171234567a")])
def test_rejects_bad_input(ctx, name, room, phone):
    with pytest.raises(Invalid):
        ctx.members.add(name, room, phone)

def test_missing_member(ctx):
    with pytest.raises(NotFound):
        ctx.members.get(99)
def test_delete_member(ctx):
    mid = ctx.members.add("Rafi", "B-1", "01712345678")
    ctx.members.delete(mid)
    with pytest.raises(NotFound):
        ctx.members.get(mid)