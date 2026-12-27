from search_space import random_arch, OPS
from controller import make_disguise, encode, parse_disguised, build_disguised_prompt

enc, dec = make_disguise(0)
for _ in range(1000):
    arch = random_arch(4)
    back = parse_disguised(encode(arch, enc), dec)
    assert back.to_arch_str() == arch.to_arch_str()

prompt = build_disguised_prompt([(arch, 91.23)], enc)
for word in ["NAS", "NATS", "CIFAR", "hp=", "~"] + OPS:
    assert word not in prompt, word
print("OK", enc)