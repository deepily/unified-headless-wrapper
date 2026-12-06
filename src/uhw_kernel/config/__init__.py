"""
Settings readers for kernel configuration.

Importing this package registers the stand-in as `cosa.utils.util` first. This lets the verbatim copy of lupin's ConfigurationManager import without a `cosa` folder.
"""

from uhw_kernel.config.utility_stand_in import register_stand_in

register_stand_in()
