"""Router tree: registration -> admin -> modules -> menu (the fallbacks are last)."""
from aiogram import Router

from bot.handlers import admin, menu, modules, registration
from bot.handlers.common import on_error


def build_router() -> Router:
    """A fresh router tree on each call (a Router can only be attached once)."""
    root = Router(name="root")
    root.include_routers(registration.router(), admin.router(), modules.router(), menu.router())
    root.errors.register(on_error)
    return root
