from packaging.version import Version
from plone import api
from zope.component.hooks import getSite

import logging


logger = logging.getLogger(__name__)

# Plone's default condition, hardened in Plone 6.1.2
PLONE_OLD_EXPR = "object/externalEditorEnabled"
PLONE_NEW_EXPR = "object/externalEditorEnabled|nothing"
PLONE_EXPRS = (PLONE_OLD_EXPR, PLONE_NEW_EXPR)
OUR_EXPR = "object/@@externalEditorEnabled/available"


def get_plone_default_expr():
    """Return Plone's default action condition depending on version"""
    if Version(api.env.plone_version()) >= Version("6.1.2"):
        return PLONE_NEW_EXPR
    return PLONE_OLD_EXPR


def replace_extedit_condition(portal, olds, new):
    """Set the new extedit action condition (only if not already customized)"""
    category = portal.portal_actions.get("document_actions")
    action = category.get("extedit") if category is not None else None
    if action is None:
        return
    current = action.getProperty("available_expr")
    if current == new:
        return
    if current not in olds:
        logger.info(
            "extedit action condition %r was customized: left untouched", current
        )
        return
    action._setPropValue("available_expr", new)


def post_install(context):
    portal = getSite()
    replace_extedit_condition(portal, PLONE_EXPRS, OUR_EXPR)


def uninstall(context):
    portal = getSite()
    original_expr = get_plone_default_expr()
    replace_extedit_condition(portal, (OUR_EXPR,), original_expr)
