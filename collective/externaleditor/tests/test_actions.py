from collective.externaleditor.interfaces import IExternalEditorLayer
from collective.externaleditor.setuphandlers import get_plone_default_expr
from collective.externaleditor.setuphandlers import OUR_EXPR
from collective.externaleditor.setuphandlers import PLONE_EXPRS
from collective.externaleditor.setuphandlers import PLONE_NEW_EXPR
from collective.externaleditor.setuphandlers import PLONE_OLD_EXPR
from collective.externaleditor.testing import (  # noqa: E501
    COLLECTIVE_EXTERNALEDITOR_FUNCTIONAL_TESTING,
)
from plone.app.testing import applyProfile
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from unittest import mock
from zope.interface import alsoProvides

import unittest


CUSTOM_EXPR = "python:False"


class TestExteditAction(unittest.TestCase):
    layer = COLLECTIVE_EXTERNALEDITOR_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        alsoProvides(self.layer["request"], IExternalEditorLayer)
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        member = self.portal.portal_membership.getAuthenticatedMember()
        member.setMemberProperties({"ext_editor": True})
        self.action = self.portal.portal_actions.document_actions.extedit

    def listed(self, obj):
        actions = self.portal.portal_actions.listFilteredActionsFor(obj)
        return "extedit" in [a["id"] for a in actions.get("document_actions", [])]

    def available(self, obj):
        return obj.restrictedTraverse("@@externalEditorEnabled").available()

    def test_listed_only_when_available(self):
        self.portal.invokeFactory("File", "file")
        self.portal.invokeFactory("Folder", "folder")
        self.assertTrue(self.available(self.portal.file))
        self.assertTrue(self.listed(self.portal.file))
        self.assertFalse(self.available(self.portal.folder))
        self.assertFalse(self.listed(self.portal.folder))

    def test_install(self):
        self.assertEqual(self.action.available_expr, OUR_EXPR)

    def test_install_keeps_customized_condition(self):
        self.action._setPropValue("available_expr", CUSTOM_EXPR)
        applyProfile(self.portal, "collective.externaleditor:default")
        self.assertEqual(self.action.available_expr, CUSTOM_EXPR)

    def test_uninstall(self):
        applyProfile(self.portal, "collective.externaleditor:uninstall")
        self.assertEqual(self.action.available_expr, get_plone_default_expr())

    def test_uninstall_restores_plone_default(self):
        # the condition in Plone's own profile for the running version
        self.portal.portal_setup.runImportStepFromProfile(
            "profile-Products.CMFPlone:plone", "actions"
        )
        default = self.action.available_expr
        applyProfile(self.portal, "collective.externaleditor:default")
        applyProfile(self.portal, "collective.externaleditor:uninstall")
        self.assertEqual(self.action.available_expr, default)

    def test_get_plone_default_expr(self):
        versions = {
            "6.0.16": PLONE_OLD_EXPR,
            "6.1.1": PLONE_OLD_EXPR,
            "6.1.2a1": PLONE_OLD_EXPR,
            "6.1.2": PLONE_NEW_EXPR,
            "6.2.3": PLONE_NEW_EXPR,
        }
        for version, expr in versions.items():
            with mock.patch(
                "plone.api.env.plone_version",
                return_value=version,
            ):
                self.assertEqual(get_plone_default_expr(), expr)

    def test_uninstall_keeps_customized_condition(self):
        self.action._setPropValue("available_expr", CUSTOM_EXPR)
        applyProfile(self.portal, "collective.externaleditor:uninstall")
        self.assertEqual(self.action.available_expr, CUSTOM_EXPR)

    def upgrade(self):
        setup = self.portal.portal_setup
        setup.setLastVersionForProfile("collective.externaleditor:default", "1001")
        setup.upgradeProfile("collective.externaleditor:default")

    def test_upgrade(self):
        for expr in PLONE_EXPRS:
            self.action._setPropValue("available_expr", expr)
            self.upgrade()
            self.assertEqual(self.action.available_expr, OUR_EXPR)

    def test_upgrade_keeps_customized_condition(self):
        self.action._setPropValue("available_expr", CUSTOM_EXPR)
        self.upgrade()
        self.assertEqual(self.action.available_expr, CUSTOM_EXPR)
