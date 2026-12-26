import * as Collapsible from "@radix-ui/react-collapsible";
import { useMemo, useState } from "react";
import type { TocNode } from "@/api/types";
import { cn } from "@/lib/cn";

interface TreeNode extends TocNode {
  children: TreeNode[];
}

function buildTree(nodes: TocNode[]): TreeNode[] {
  const byId = new Map<number, TreeNode>(nodes.map((n) => [n.id, { ...n, children: [] }]));
  const roots: TreeNode[] = [];
  for (const node of byId.values()) {
    const parent = node.parent_id === null ? undefined : byId.get(node.parent_id);
    (parent ? parent.children : roots).push(node);
  }
  return roots;
}

function ancestorsOf(nodes: TocNode[], id: number | null): Set<number> {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const out = new Set<number>();
  let current = id === null ? undefined : byId.get(id);
  while (current?.parent_id != null) {
    out.add(current.parent_id);
    current = byId.get(current.parent_id);
  }
  return out;
}

interface NodeProps {
  node: TreeNode;
  depth: number;
  selectedId: number | null;
  expanded: Set<number>;
  onSelect: (node: TocNode) => void;
}

function Node({ node, depth, selectedId, expanded, onSelect }: NodeProps) {
  const [open, setOpen] = useState(expanded.has(node.id));
  const hasChildren = node.children.length > 0;
  const located = node.extraction_id !== null;

  const row = (
    <button
      type="button"
      onClick={() => {
        onSelect(node);
        if (hasChildren) setOpen((o) => !o);
      }}
      className={cn(
        "flex w-full items-baseline gap-2 rounded-sm py-1 pr-2 text-left text-[13px]",
        node.id === selectedId ? "bg-sunken font-medium" : "hover:bg-sunken/60",
        !located && "text-muted",
      )}
      style={{ paddingLeft: depth * 14 + 6 }}
    >
      <span className="w-3 shrink-0 text-center text-muted">
        {hasChildren ? (open ? "▾" : "▸") : ""}
      </span>
      <span className="min-w-0 flex-1 truncate">{node.title}</span>
      {!located && <span className="shrink-0 text-[10px] uppercase text-bad">missing</span>}
      <span className="shrink-0 text-xs tabular-nums text-muted">{node.page_number}</span>
    </button>
  );

  if (!hasChildren) return row;
  return (
    <Collapsible.Root open={open} onOpenChange={setOpen}>
      {row}
      <Collapsible.Content>
        {node.children.map((child) => (
          <Node
            key={child.id}
            node={child}
            depth={depth + 1}
            selectedId={selectedId}
            expanded={expanded}
            onSelect={onSelect}
          />
        ))}
      </Collapsible.Content>
    </Collapsible.Root>
  );
}

export function TocTree({
  nodes,
  selectedId,
  onSelect,
}: {
  nodes: TocNode[];
  selectedId: number | null;
  onSelect: (node: TocNode) => void;
}) {
  const roots = useMemo(() => buildTree(nodes), [nodes]);
  const expanded = useMemo(() => ancestorsOf(nodes, selectedId), [nodes, selectedId]);
  return (
    <div className="py-1">
      {roots.map((node) => (
        <Node
          key={node.id}
          node={node}
          depth={0}
          selectedId={selectedId}
          expanded={expanded}
          onSelect={onSelect}
        />
      ))}
    </div>
  );
}
