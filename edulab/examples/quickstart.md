# 快速上手：命令配方

照抄这些命令跑通几何与函数两条链路时读。`<skill>` 指本技能安装目录
（如 `~/.claude/skills/edulab`）。运行前先 `cd` 到对应 scripts 目录，或用绝对路径替换。

## 几何题

```bash
# 1. 写 spec JSON
cat > /tmp/spec.json << 'EOF'
{
  "title": "正方体线面角",
  "solid": "cube",
  "params": {"side": 1},
  "query": {"type": "line_plane_angle", "line": ["A1","B"], "plane": ["A","D","C"]}
}
EOF

# 2. 求解(Python 3 + sympy)
cd <skill>/scripts/geometry
python3 geometry_solver.py /tmp/spec.json /tmp/scene.json

# 3. 生成 HTML(--offline 内联 Three.js, 无网可开)
python3 build_html.py /tmp/scene.json /tmp/out.html --offline
```

## 函数图

```bash
cd <skill>/scripts/function

# 参数族: family + params JSON
echo '{"a":1,"b":0,"c":-1}' > /tmp/p.json
python3 function_engine.py quadratic /tmp/p.json /tmp/scene.json
python3 build_html.py /tmp/scene.json /tmp/out.html

# 自由表达式(custom): 表达式经 safe_expr 解析, 非法输入拒绝
echo '{"expr":"sin(x)/x"}' > /tmp/c.json
python3 function_engine.py custom /tmp/c.json /tmp/scene2.json

# 多函数对比(multi)
cat > /tmp/m.json << 'EOF'
{"items":[{"expr":"x^2","label":"y=x^2"},{"expr":"-x^2+3","label":"y=-x^2+3"}]}
EOF
python3 function_engine.py multi /tmp/m.json /tmp/scene3.json
```

## 样例 spec 清单

`examples/` 目录自带 17 个可直接运行的 spec，覆盖几何 14 个与函数 3 个：

- 几何：`examples/geom_line_plane_angle.json`、`examples/geom_line_line_angle.json`、
  `examples/geom_dihedral_angle.json`、`examples/geom_point_plane_distance.json`、
  `examples/geom_skew_distance.json`、`examples/geom_volume_tetra.json`、
  `examples/geom_parallel_perp.json`、`examples/geom_circumsphere.json`、
  `examples/geom_insphere.json`、`examples/geom_three_views.json`、
  `examples/geom_net.json`、`examples/geom_surface_path.json`、
  `examples/geom_surface_volume.json`、`examples/geom_pyramid_apex_angle.json`
- 函数：`examples/func_quadratic.json`、`examples/func_custom.json`、`examples/func_multi.json`
