def banner_text(flags):
    # value comes from remote config
    return flags.get_value("banner-text") or "Hello"
