from aiogram.fsm.state import State, StatesGroup

class PostFlow(StatesGroup):
    content = State()
    buttons = State()
    schedule = State()

class EditFlow(StatesGroup):
    content = State()
