//////////////////////////////////////////////////////////
// Desc   : Collision Detection OptTree + Cache System
// Author : ForserX
//////////////////////////////////////////////////////////
#pragma once
#include <Opcode.h>

class CDB_OptimizeTree : public Opcode::AABBNoLeafTree
{
public:
	CDB_OptimizeTree();
	~CDB_OptimizeTree();

	void Store(IWriter* pWriter);
	bool Restore(IReader* pReader);

	bool Build(Opcode::AABBTree* tree);

	// Nodes that lie in a mapped file and are not freed here
	void Borrow(Opcode::AABBNoLeafNode* Nodes, udword Count)
	{
		R_ASSERT(mNodes == nullptr);
		mNodes = Nodes;
		mNbNodes = Count;
		bBorrowed = true;
	}

private:
	bool bBorrowed = false;
};