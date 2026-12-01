"""
The settings readers. Importing this package registers the stand-in as `cosa.utils.util` first, so the verbatim
copy of lupin's ConfigurationManager beside it imports without a `cosa` folder.
"""

from uhw_kernel.config.utility_stand_in import register_stand_in

register_stand_in()
