using System;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace MyMascot;

/// <summary>창을 맨 앞으로 올리되 키보드 입력(포커스)은 빼앗지 않는다.
/// (BringToFront 는 창을 활성화해서, 메모 입력 중에 병아리가 말하면 글자가 안 써지는 문제가 있었다)</summary>
internal static class NoActivate
{
	public const int WS_EX_NOACTIVATE = 0x08000000;

	[DllImport("user32.dll")]
	private static extern bool SetWindowPos(IntPtr hWnd, IntPtr after, int x, int y, int cx, int cy, uint flags);

	private static readonly IntPtr HWND_TOPMOST = new IntPtr(-1);

	private const uint SWP_NOSIZE = 0x1, SWP_NOMOVE = 0x2, SWP_NOACTIVATE = 0x10, SWP_NOOWNERZORDER = 0x200;

	public static void Raise(Control c)
	{
		if (c == null || c.IsDisposed || !c.IsHandleCreated)
		{
			return;
		}
		SetWindowPos(c.Handle, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE | SWP_NOOWNERZORDER);
	}
}
