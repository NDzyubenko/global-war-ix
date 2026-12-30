#pragma once
#include <d3d11.h>
#include <atomic>
#include "RHI.h"

class CD3D11Buffer : 
	public IRHIBuffer
{
public:
	CD3D11Buffer();
	~CD3D11Buffer();

	void Create(const RHIBufferDesc& desc = {}, const RHIBufferSubresource* pSubresource = nullptr);

	bool Map(ERHI_BUFFER_MAP MapType, u32 MapFlags, RHIMappedSubresource* pData) override;
	void Unmap() override;

	void UpdateSubresource(void* pData, u32 Size) override;

	void SetVertexBuffer(u32 StartSlot, const u32 Stride, const u32 Offset) override;
	void SetIndexBuffer(bool Is32BitBuffer, u32 Offset) override;

	void AddRef() override;
	u32 Release() override;

	ID3D11Buffer* GetD3DObject();

	// [GW compat] a wrapper whose data comes and goes (level tiles); returns the previous buffer
	ID3D11Buffer* Swap(ID3D11Buffer* Buffer) { return m_pBuffer.exchange(Buffer); }

private:
	std::atomic<ID3D11Buffer*> m_pBuffer;
	std::atomic<u32> m_refs{ 1 };
	RHIBufferDesc m_bufferDesc;
};