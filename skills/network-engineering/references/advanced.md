# Verify redundancy under shared-path failure

Two nominally independent circuits each carry 4 Gbit/s on a 10 Gbit/s link. Their backup paths converge on a single 6 Gbit/s uplink. Both circuits can pass individual failover tests while simultaneous failover overloads the shared segment by 2 Gbit/s before overhead.

Draw the actual dependencies from source through return path. Include conduit, power feed, provider edge, tunnel endpoints, NAT capacity, route advertisements and control plane. Mark shared components explicitly.

For each credible failure list lost components, surviving paths, aggregate demand by direction, effective capacity, convergence time and applications that must remain usable. Include maintenance plus one failure when required. Recalculate with the permitted traffic shedding policy.

Test route withdrawal and silent upstream loss separately in a lab. A live local link can mask an unusable upstream. Verify both directions, stateful devices and restoration stability. Give the failing scenario and specific capacity or path change required before claiming redundancy.
