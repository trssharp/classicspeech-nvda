"""Shared ClassicSpeech settings config helpers.

This module intentionally contains only primitives used across multiple
settings panels/config modules. Panel-specific helpers belong in separate
`*_config.py` modules.
"""
import copy

import config
import globalPluginHandler
import logHandler

from ..nvda_settings_backup import set_nvda_setting


log = logHandler.log


def _to_plain_data(value):
	"""Copy owned settings literally, including nested ConfigObj sections."""
	from ..config_raw import to_plain_data
	return to_plain_data(value)


def _normalize_late_registered_boolean_values(section, spec):
	"""Convert ConfigObj's late-schema ``"True"``/``"False"`` leaves safely.

	NVDA may expose values in an add-on section registered after configuration
	loading as strings. Only schema-declared Boolean leaves are converted: custom
	messages and user-provided text are never interpreted as Boolean values.
	"""
	if not hasattr(section, "get") or not hasattr(spec, "items"):
		return
	for key, key_spec in spec.items():
		if key == "__many__":
			try:
				dynamic_keys = list(section.keys())
			except Exception:
				dynamic_keys = []
			for dynamic_key in dynamic_keys:
				try:
					dynamic_value = section.get(dynamic_key)
				except Exception:
					continue
				_normalize_late_registered_boolean_values(dynamic_value, key_spec)
			continue
		try:
			value = section.get(key)
		except Exception:
			continue
		if str(key_spec).strip().lower().startswith("boolean("):
			if isinstance(value, str):
				section[key] = value.strip().lower() in {"1", "true", "yes", "on"}
		elif hasattr(key_spec, "items"):
			_normalize_late_registered_boolean_values(value, key_spec)


#: The section object most recently normalized by ``_read_classic_speech_section``.
_normalized_section = None


def _ensure_classic_speech_section():
	"""Return the base ClassicSpeech config section.

	ClassicSpeech registers its top-level section as base-only. Text processing
	settings must read and write that same base section, not a transient layered
	profile view, otherwise the settings panel and speech hook can disagree.
	"""
	global _normalized_section
	try:
		baseConf = config.conf.profiles[0]
	except Exception:
		baseConf = config.conf

	if "classicSpeech" not in baseConf:
		baseConf["classicSpeech"] = {}
	conf = baseConf["classicSpeech"]
	try:
		spec = config.conf.spec.get("classicSpeech", {})
		if not spec:
			from ..plugin_config import _CLASSIC_SPEECH_SPEC
			spec = _CLASSIC_SPEECH_SPEC
		_normalize_late_registered_boolean_values(conf, spec)
	except Exception:
		log.debug("ClassicSpeech: could not normalize late Boolean config values", exc_info=True)

	if "profileData" not in conf:
		conf["profileData"] = {}
	if "profileBehaviorData" not in conf:
		conf["profileBehaviorData"] = {}

	_normalized_section = conf
	return conf


def _read_classic_speech_section():
	"""Return the base section for speech-path getters.

	Getters such as the debug-logging check run several times for every speech
	sequence. The full schema normalization runs once per loaded section object;
	callers must coerce values with ``_as_bool`` so a string written later is
	still interpreted correctly.
	"""
	try:
		baseConf = config.conf.profiles[0]
	except Exception:
		baseConf = config.conf
	try:
		conf = baseConf["classicSpeech"]
	except Exception:
		return _ensure_classic_speech_section()
	if conf is _normalized_section:
		return conf
	return _ensure_classic_speech_section()


def _as_bool(value, default=False) -> bool:
	"""Interpret ConfigObj Boolean leaves, including late-registered strings."""
	if value is None:
		return bool(default)
	if isinstance(value, str):
		return value.strip().lower() in {"1", "true", "yes", "on"}
	return bool(value)


def _forget_normalized_section():
	"""Force the next speech-path read to normalize again (tests and reloads)."""
	global _normalized_section
	_normalized_section = None


def _replace_section_contents(section, plain_data: dict):
	try:
		for key in list(section.keys()):
			try:
				del section[key]
			except Exception:
				pass
	except Exception:
		pass

	for key, value in plain_data.items():
		section[key] = copy.deepcopy(value)


def _get_running_classic_speech_plugin():
	try:
		return next(
			(
				p
				for p in globalPluginHandler.runningPlugins
				if p.__class__.__module__.startswith("globalPlugins.classicSpeech")
			),
			None,
		)
	except Exception:
		return None


def _get_live_verbosity_manager():
	plugin = _get_running_classic_speech_plugin()
	if plugin and hasattr(plugin, "processor") and hasattr(plugin.processor, "verbosity"):
		return plugin.processor.verbosity
	return None


def _get_nvda_setting(section: str, key: str, default=False):
	try:
		return bool(config.conf[section][key])
	except Exception:
		return bool(default)


def _set_nvda_setting(section: str, key: str, value):
	"""Set one of NVDA's own settings, recording its earlier value for a reset."""
	try:
		set_nvda_setting((section,), key, bool(value))
	except Exception:
		log.exception(f"Failed to set NVDA config {section}.{key}")






