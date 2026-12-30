from search_space import random_arch, OPS
from controller import make_plain_names, encode, parse_hidden, build_hidden_prompt

enc, dec = make_plain_names()
for _ in range(1000):
    arch = random_arch(4)
    back = parse_hidden(encode(arch, enc), dec)
    assert back.to_arch_str() == arch.to_arch_str()

prompt = build_hidden_prompt([(arch, 91.23)], enc)
for word in ["NAS", "NATS", "CIFAR", "~", "op_", "nor_"]:
    assert word not in prompt, word
for name in dec:
    assert name in prompt, name
print("OK", enc)