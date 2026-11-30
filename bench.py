

def lookup(api, idx):
    valid = api.get_more_info(idx, 'cifar10-valid', hp='200', is_random=False)['valid-accuracy']
    test = api.get_more_info(idx, 'cifar10', hp='200', is_random=False)['test-accuracy']
    api.clear_params(idx)
    return valid, test

def query(api, arch_str):
    idx = api.query_index_by_arch(arch_str)
    assert idx >= 0, f"invalid arch string: {arch_str}"
    valid, test = lookup(api, idx)
    return idx, valid, test