"""Opt-in real wx quick editor on a private, never-activated Windows desktop."""
import ctypes
from ctypes import wintypes as w
import importlib.util
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace as NS

NATIVE = "--native" in sys.argv
if NATIVE:
    sys.argv.remove("--native")


@unittest.skipUnless(NATIVE and sys.platform == "win32", "Use --native on Windows with reference wx")
class NativeQuickEditor(unittest.TestCase):
    def test_native_default_save_and_cancel(self):
        # Run before loading wx. Never switch the input desktop or send key events.
        user = ctypes.WinDLL("user32", use_last_error=True)
        user.CreateDesktopW.argtypes = (w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p)
        user.CreateDesktopW.restype = w.HANDLE
        user.SetThreadDesktop.argtypes = (w.HANDLE,)
        kernel = ctypes.WinDLL("kernel32")
        desktop = user.CreateDesktopW(f"ClassicSpeech-wx-{kernel.GetCurrentProcessId()}", None, None, 0, 0x10000000, None)
        if not desktop:
            raise ctypes.WinError(ctypes.get_last_error())
        if not user.SetThreadDesktop(desktop):
            error = ctypes.WinError(ctypes.get_last_error())
            user.CloseDesktop.argtypes = (w.HANDLE,)
            user.CloseDesktop(desktop)
            raise error
        # The standalone process owns this desktop until exit. wx may retain
        # native windows after App destruction, so don't switch desktops later.
        self.exercise_editor()

    def exercise_editor(self):
        import wx
        from classic_speech_custom_label_suggestions_harness import EditorFixture, editor, Library

        app = wx.App(False)
        case = EditorFixture()
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.runtime.dialog = None
        # Load the actual sizing/labelling helper without importing NVDA's GUI
        # package initializer (which requires a running NVDA configuration).
        helper_path = Path(os.environ["CLASSICSPEECH_NVDA_MASTER"]) / "source/gui/guiHelper.py"
        spec = importlib.util.spec_from_file_location("gui.guiHelper", helper_path)
        assert spec is not None and spec.loader is not None, helper_path
        gui_helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gui_helper)

        def click(control):
            event = wx.CommandEvent(wx.EVT_BUTTON.typeId, control.GetId())
            event.SetEventObject(control)
            self.assertTrue(control.GetEventHandler().ProcessEvent(event))

        errors = []
        modal_codes = []
        original = wx.Dialog
        for save_result in (False, True):
            class ProbeDialog(original):
                def ShowModal(dialog):
                    def during_modal():
                        try:
                            self.assertTrue(dialog.IsModal())
                            field = next(c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl))
                            suggest = next(c for c in dialog.GetChildren() if c.GetLabel() == "Su&ggest name")
                            save = dialog.FindWindowById(wx.ID_SAVE, dialog)
                            cancel = dialog.FindWindowById(wx.ID_CANCEL, dialog)
                            self.assertEqual([x for x in dialog.GetChildren() if x in (field, suggest, save, cancel)],
                                             [field, suggest, save, cancel])
                            self.assertEqual(dialog.GetDefaultItem(), save)
                            click(suggest)
                            self.assertEqual(field.GetValue(), "Suggested task")
                            self.assertEqual(field.GetSelection(), (0, len("Suggested task")))
                            self.assertFalse(case.lib.path.exists())
                            field.ChangeValue("Reviewed name")
                            # Activate the registered toolkit default, or the
                            # stock Cancel command. No OS input or key routing.
                            click(dialog.GetDefaultItem() if save_result else cancel)
                        except BaseException as error:
                            errors.append(error)
                            if dialog.IsModal():
                                dialog.EndModal(wx.ID_CANCEL)

                    def timeout():
                        errors.append(AssertionError("Native command did not close the modal"))
                        if dialog.IsModal():
                            dialog.EndModal(wx.ID_CANCEL)

                    deadline = wx.CallLater(2000, timeout)
                    wx.CallAfter(during_modal)
                    try:
                        code = super().ShowModal()
                    finally:
                        deadline.Stop()
                    modal_codes.append(code)
                    return code

            main_frame = Mock()
            gui = NS(mainFrame=main_frame, guiHelper=gui_helper)
            # Supply a real wx parent; only its NVDA popup hooks are stubbed.
            frame = wx.Frame(None)
            frame.prePopup, frame.postPopup = main_frame.prePopup, main_frame.postPopup
            gui.mainFrame = frame
            try:
                with patch.dict(sys.modules, {"gui": gui, "gui.guiHelper": gui_helper}), \
                        patch.object(wx, "Dialog", ProbeDialog), \
                        patch.object(editor, "suggest_name", return_value="Suggested task") as lookup, \
                        patch.object(editor, "speak_message"):
                    editor.show_editor(case.session)
                if errors:
                    raise errors[0]
                lookup.assert_called_once()
                self.assertIsNone(case.runtime.dialog)
                self.assertEqual(case.lib.path.exists(), save_result)
                main_frame.prePopup.assert_called_once()
                main_frame.postPopup.assert_called_once()
            finally:
                frame.Destroy()
                app.ProcessPendingEvents()

        self.assertEqual(modal_codes, [wx.ID_CANCEL, wx.ID_OK])
        self.assertEqual(Library(case.lib.path.parent).lookup(case.session.selector), "Reviewed name")
        print(f"wx {wx.version()}: real modal, toolkit default Save, stock Cancel, selection and isolated store; no OS input", flush=True)


if __name__ == "__main__":
    unittest.main()
