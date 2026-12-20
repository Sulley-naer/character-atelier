"""Feature probes shared by Blender workers. No bpy dependency at import time."""


def action_curves(action):
    """Walk all slots, or use legacy F-curves on builds without Action layers."""
    if not hasattr(action, 'layers'):
        yield from action.fcurves
        return
    for layer in action.layers:
        for strip in layer.strips:
            for bag in getattr(strip, 'channelbags', ()):
                yield from bag.fcurves


def cpu_denoising():
    # Only disable when the installed Cycles build explicitly reports no OIDN.
    try:
        import _cycles
    except ImportError:
        return True
    supported = getattr(_cycles, 'with_openimagedenoise', True)
    if not supported:
        print('No OpenImageDenoise in this Cycles build. Review noise before approving renders.')
    return bool(supported)
