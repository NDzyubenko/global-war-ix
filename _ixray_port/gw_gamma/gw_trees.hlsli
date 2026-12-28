// [GW IX] Light on the leaves of the trees. A crown is made of a few dozen flat cards, and each was lit as a wall: next
// to a blazing one hung a black one. Here the crown is lit as one round body.
#define GW_LEAF_ROUND 0.75f // 0 = every card on its own, 1 = the crown is a smooth ball
#define GW_LEAF_UP 0.55f    // how much the crown looks up to the sky
#define GW_LEAF_GLOSS 0.12f // the leaves shone like oilcloth; 1 = as it was

// N and the answer are in world space, Trunk is the root of the tree
float3 GwLeafNormal(float3 N, float3 World, float3 Trunk)
{
	float2 Out = World.xz - Trunk.xz;
	float3 Round = normalize(float3(Out / max(length(Out), 0.3f), GW_LEAF_UP).xzy);
	N = normalize(N);
	// a card is painted on both sides: the side does not matter
	return normalize(lerp(dot(N, Round) < 0.0f ? -N : N, Round, GW_LEAF_ROUND));
}
