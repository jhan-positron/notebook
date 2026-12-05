import torch, torch.nn as nn, torch.nn.functional as F
torch.manual_seed(0)
B, N, H, HD = 2, 6, 3, 4
outs = [torch.randn(B, H, HD) for _ in range(N)]
tr = torch.stack(outs, dim=2).transpose(1, 2)
print("transposed contiguous:", tr.is_contiguous(), tuple(tr.shape), "strides", tr.stride())
v96 = tr.view(B, N, H, HD)
print("after view (same shape):", v96.is_contiguous(), v96.stride())
norm = nn.RMSNorm(HD, eps=1e-6)
n100 = norm(v96)
print("after RMSNorm:", n100.is_contiguous(), n100.stride())
gate = torch.randn(B, N, H, HD)
g101 = n100 * F.silu(gate)
print("after the gate multiply:", g101.is_contiguous(), g101.stride())
try:
    print("view ok:", tuple(g101.view(B, N, H * HD).shape))
except RuntimeError as e:
    print("view failed:", e)
# plain elementwise op on the transposed tensor, for comparison
e = v96 * 2.0
print("v96 * 2.0 contiguous:", e.is_contiguous(), e.stride())
e2 = v96 * gate
print("v96 * gate contiguous:", e2.is_contiguous(), e2.stride())
